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
        self.rules = []
        self.watch = defaultdict(list)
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
        self.expansion -= self.size ** len(variables) * (len(args) + 1)
        if self.expansion < 0:
            raise Limit
        rows = []
        for values in product(self.domain, repeat=len(variables)):
            env = dict(zip(variables, values))
            point = tuple(env.get(x, x) for x in args)
            cell = self.cell(kind, name, point)
            rows.append((tuple(1 << v for v in values), cell))
        out = self.terms[key] = self.allocate(kind)
        self.register((out, variables, rows), [out, *variables, *(r[1] for r in rows)])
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
        support = [0] * len(variables)
        possible = 0
        only = None
        for bits, cell in rows:
            if not masks[cell] & masks[out]:
                continue
            for i, x in enumerate(variables):
                if not bits[i] & masks[x]:
                    break
            else:
                only = cell if possible == 0 else None
                possible |= masks[cell]
                for i, bit in enumerate(bits):
                    support[i] |= bit
        self.narrow(masks, changed, out, possible)
        for i, x in enumerate(variables):
            self.narrow(masks, changed, x, support[i])
        if only is not None:
            self.narrow(masks, changed, only, masks[out])

    def propagate(self, masks, initial):
        pending = deque(initial)
        queued = set(pending)
        while pending:
            index = pending.popleft()
            queued.remove(index)
            out, variables, rows = self.rules[index]
            self.work -= len(rows)
            if self.work < 0:
                raise Limit
            changed = []
            if out is None:
                self.clause(masks, changed, rows)
            else:
                self.element(masks, changed, out, variables, rows)
            for x in changed:
                for item in self.watch[x]:
                    if item not in queued:
                        pending.append(item)
                        queued.add(item)

    def search(self, masks, initial):
        if self.nodes >= MAX_NODES:
            raise Limit
        self.nodes += 1
        try:
            self.propagate(masks, initial)
        except Conflict:
            return None
        # Up to relabeling, the next name can use any earlier object or
        # one fresh object. In particular two names can denote the same one.
        used = 0
        for x in self.names:
            if masks[x].bit_count() > 1:
                choices = masks[x] & ((2 << used) - 1)
                break
            used = max(used, masks[x].bit_length())
        else:
            x = min(
                (v for v in self.cells.values() if masks[v].bit_count() > 1),
                key=lambda v: masks[v].bit_count(),
                default=None,
            )
            if x is None:
                return masks
            choices = masks[x]
        while choices:
            choice = choices & -choices
            choices ^= choice
            branch = masks.copy()
            branch[x] = choice
            result = self.search(branch, self.watch[x])
            if result is not None:
                return result
        return None

    def solve(self, clauses):
        self.ground(clauses)
        self.names = [v for (kind, _, _), v in self.cells.items() if kind == "const"]
        answer = self.search(self.masks, range(len(self.rules)))
        if answer is None:
            return None
        return {
            key: bool(answer[x] & 2) if key[0] == "pred" else answer[x].bit_length() - 1
            for key, x in self.cells.items()
        }
