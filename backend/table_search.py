"""Bounded finite-domain propagation for unknown function tables.

Ground the clauses over one size. Each table cell and each intermediate
application gets a bit set of allowed results. A nested application links
its result to a choice of cells. Narrowing a result can therefore narrow
the arguments too. Only the original formula checker can accept a model.
"""

from collections import defaultdict, deque
from itertools import product

MAX_EXPANSION = 100_000
MAX_VISITS = 400_000
MAX_LINKS = 200_000
MAX_NODES = 2048
MAX_CELLS = 256


class Limit(Exception):
    """The search budget was spent. This size is inconclusive."""


class Conflict(Exception):
    """A constraint has no support in the current branch."""


class Tables:
    def __init__(self, size):
        self.size = size
        self.domain = range(size)
        self.full = (1 << size) - 1
        # The first size variables stand for fixed elements. Boolean truth
        # has its own slot even in the one-object domain.
        self.masks = [1 << i for i in self.domain] + [2]
        self.cells = {}
        self.terms = {}
        self.layouts = {}
        self.rules = []
        self.watch = defaultdict(list)
        self.links = MAX_LINKS
        self.expansion = MAX_EXPANSION
        self.work = MAX_VISITS
        self.nodes = 0

    def allocate(self, kind):
        self.masks.append(3 if kind == "pred" else self.full)
        return len(self.masks) - 1

    def register(self, rule, variables):
        index = len(self.rules)
        self.rules.append(rule)
        for x in set(variables):
            if x > self.size:
                self.links -= 1
                if self.links < 0:
                    raise Limit
                self.watch[x].append(index)

    def cell(self, kind, name, args):
        key = kind, name, args
        if key not in self.cells:
            if len(self.cells) >= MAX_CELLS:
                raise Limit
            self.cells[key] = self.allocate(kind)
        return self.cells[key]

    def lookup(self, kind, name, args):
        if all(x < self.size for x in args):
            return self.cell(kind, name, args)
        key = kind, name, args
        if key in self.terms:
            return self.terms[key]
        # Only arguments whose values are not fixed can vary across rows.
        variables = tuple(dict.fromkeys(x for x in args if x >= self.size))
        # Terms with the same fixed arguments and pattern of repeated
        # inputs share their lookup rows, even if their argument terms differ.
        layout = (
            kind,
            name,
            tuple(x if x < self.size else -1 - variables.index(x) for x in args),
        )
        if layout in self.layouts:
            rows = self.layouts[layout]
        else:
            self.expansion -= self.size ** len(variables) * (len(args) + 1)
            if self.expansion < 0:
                raise Limit
            rows = []
            for values in product(self.domain, repeat=len(variables)):
                env = dict(zip(variables, values))
                point = tuple(env.get(x, x) for x in args)
                cell = self.cell(kind, name, point)
                rows.append(cell)
            self.layouts[layout] = rows
        out = self.terms[key] = self.allocate(kind)
        self.register((out, variables, rows), [out, *variables, *rows])
        return out

    def term(self, term, env):
        self.expansion -= 1
        if self.expansion < 0:
            raise Limit
        if term.type == "var":
            return env[term.name]
        args = tuple(self.term(t, env) for t in term.args)
        return self.lookup(term.type, term.name, args)

    def ground(self, clauses):
        for clause in clauses:
            names = sorted(clause.get_variables())
            self.expansion -= self.size ** len(names) * (
                len(names) + len(clause.literals)
            )
            if self.expansion < 0:
                raise Limit
            for values in product(self.domain, repeat=len(names)):
                env = dict(zip(names, values))
                tests = []
                for lit in clause.literals:
                    args = tuple(self.term(t, env) for t in lit.terms)
                    if lit.predicate == "=":
                        a, b = args
                    else:
                        a = self.lookup("pred", lit.predicate, args)
                        b = self.size
                    tests.append((a, b, lit.negated))
                self.register(
                    (None, None, tests), (v for a, b, _ in tests for v in (a, b))
                )

    @staticmethod
    def narrow(masks, changed, x, mask):
        allowed = masks[x] & mask
        if not allowed:
            raise Conflict
        if masks[x] != allowed:
            masks[x] = allowed
            changed.append(x)

    def clause(self, masks, changed, tests):
        unit = None
        for a, b, negative in tests:
            x, y = masks[a], masks[b]
            if a == b or (x == y and x.bit_count() == 1):
                if not negative:
                    return
            elif not x & y:
                if negative:
                    return
            elif unit is not None:
                return
            else:
                unit = a, b, negative
        if unit is None:
            raise Conflict
        a, b, negative = unit
        x, y = masks[a], masks[b]
        if not negative:
            self.narrow(masks, changed, a, y)
            self.narrow(masks, changed, b, x)
        elif x.bit_count() == 1:
            self.narrow(masks, changed, b, ~x)
        elif y.bit_count() == 1:
            self.narrow(masks, changed, a, ~y)

    def element(self, masks, changed, out, variables, rows):
        # For one variable, project the viable lookup rows onto both the
        # input and output. A repeated argument shares the same variable.
        if len(variables) == 1:
            arg = variables[0]
            choices = masks[arg]
            self.work -= choices.bit_count()
            support = possible = 0
            while choices:
                bit = choices & -choices
                choices ^= bit
                results = masks[rows[bit.bit_length() - 1]]
                if results & masks[out]:
                    support |= bit
                    possible |= results
            self.narrow(masks, changed, arg, support)
            self.narrow(masks, changed, out, possible)
            if support.bit_count() > 1:
                return
            offset = support.bit_length() - 1
        else:
            # Avoid scanning a Cartesian product on every update. Wait
            # until the inputs determine a row. All are watched above.
            self.work -= 1
            offset = 0
            for arg in variables:
                if masks[arg].bit_count() != 1:
                    return
                offset = offset * self.size + masks[arg].bit_length() - 1
        cell = rows[offset]
        self.narrow(masks, changed, cell, masks[out])
        self.narrow(masks, changed, out, masks[cell])

    def propagate(self, masks, initial):
        pending = deque(initial)
        queued = set(pending)
        while pending:
            index = pending.popleft()
            queued.remove(index)
            out, variables, rows = self.rules[index]
            if self.work <= 0:
                raise Limit
            changed = []
            if out is None:
                self.work -= len(rows)
                self.clause(masks, changed, rows)
            else:
                self.element(masks, changed, out, variables, rows)
            if self.work < 0:
                raise Limit
            for x in changed:
                for item in self.watch[x]:
                    if item not in queued:
                        pending.append(item)
                        queued.add(item)

    def search(self, masks, initial, used=0):
        if self.nodes >= MAX_NODES:
            raise Limit
        self.nodes += 1
        try:
            self.propagate(masks, initial)
        except Conflict:
            return None
        # A permutation fixing labels 0..used-1 preserves every decision
        # on this path. Prefer cells whose arguments use only those labels.
        # When a new argument is needed, reserve that prefix too. Only one
        # representative of the remaining interchangeable outputs is needed.
        predicate = False
        for x in self.names:
            if masks[x].bit_count() > 1:
                break
            used = max(used, masks[x].bit_length())
        else:
            best = None
            for cell, prefix, is_predicate in self.entries:
                width = masks[cell].bit_count()
                if width == 1:
                    continue
                rank = max(used, prefix), width
                if best is None or rank < best:
                    best = rank
                    x, predicate = cell, is_predicate
            if best is None:
                return masks
            used = best[0]
        # Boolean results never introduce a domain label.
        choices = masks[x] if predicate else masks[x] & ((2 << used) - 1)
        while choices:
            choice = choices & -choices
            choices ^= choice
            branch = masks.copy()
            branch[x] = choice
            count = used if predicate else max(used, choice.bit_length())
            result = self.search(branch, self.watch[x], count)
            if result is not None:
                return result
        return None

    def solve(self, clauses):
        self.ground(clauses)
        self.names = [v for (kind, _, _), v in self.cells.items() if kind == "const"]
        self.entries = [
            (x, max(args, default=-1) + 1, kind == "pred")
            for (kind, _, args), x in self.cells.items()
            if kind != "const"
        ]
        answer = self.search(self.masks, range(len(self.rules)))
        if answer is None:
            return None
        return {
            key: bool(answer[x] & 2) if key[0] == "pred" else answer[x].bit_length() - 1
            for key, x in self.cells.items()
        }
