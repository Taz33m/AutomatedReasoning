"""A second finite search for pure relations, without Skolem functions.

Expand quantifiers over one candidate domain and express the result as
propositional clauses. Branch only on visible relation cells. A miss here
never constitutes a proof, even if every assignment at this size fails.
"""

from collections import defaultdict
from itertools import product

MAX_EXPANSION = 50_000
MAX_VISITS = 100_000
TRUE = 1


class Limit(Exception):
    pass


class Grounding:
    def __init__(self, size, arities):
        self.domain = range(size)
        self.cells = {}
        for name, arity in arities.items():
            for point in product(self.domain, repeat=arity):
                self.cells[name, point] = len(self.cells) + 2
        self.gates = {}
        self.clauses = []
        self.work = MAX_EXPANSION

    def combine(self, args, conjunction):
        # Use signed literals so one kind of gate suffices, by De Morgan.
        sign = 1 if conjunction else -1
        inputs = set()
        for arg in args:
            lit = sign * arg
            if lit == -TRUE or -lit in inputs:
                return -sign
            if lit != TRUE:
                inputs.add(lit)
        if not inputs:
            return sign
        if len(inputs) == 1:
            return sign * inputs.pop()
        key = tuple(sorted(inputs))
        if key not in self.gates:
            gate = len(self.cells) + len(self.gates) + 2
            self.gates[key] = gate
            # gate iff the conjunction of its inputs
            self.clauses.extend((-gate, i) for i in key)
            self.clauses.append((gate, *(-i for i in key)))
        return sign * self.gates[key]

    def expand(self, node, env):
        self.work -= 1
        if self.work < 0:
            raise Limit
        op = node[0]
        if op == "atom":
            atom = node[1]
            point = tuple(env[t.name] for t in atom.terms)
            if atom.predicate == "=":
                return TRUE if point[0] == point[1] else -TRUE
            return self.cells[atom.predicate, point]
        if op in ("true", "false"):
            return TRUE if op == "true" else -TRUE
        if op in ("forall", "exists"):
            return self.combine(
                (self.expand(node[2], {**env, node[1]: i}) for i in self.domain),
                op == "forall",
            )
        left = self.expand(node[1], env)
        if op == "not":
            return -left
        right = self.expand(node[2], env)
        if op == "iff":
            return self.combine(
                (
                    self.combine((-left, right), False),
                    self.combine((-right, left), False),
                ),
                True,
            )
        return self.combine((-left if op == "implies" else left, right), op == "and")

    def solve(self, formulas):
        # Keep existential alternatives together. A single true cell can
        # witness several instances without a separate choice for each one.
        goals = [self.expand(f, {}) for f in formulas]
        goals[-1] = -goals[-1]
        index = defaultdict(list)
        for clause in self.clauses:
            for literal in clause:
                index[literal].append(clause)
        self.work = MAX_VISITS

        def search(known, pending):
            while pending:
                literal = pending.pop()
                if -literal in known:
                    return None
                if literal in known:
                    continue
                known.add(literal)
                for clause in index[-literal]:
                    self.work -= 1
                    if self.work < 0:
                        raise Limit
                    unit = None
                    for other in clause:
                        if other in known:
                            break
                        if -other not in known:
                            if unit is not None:
                                break
                            unit = other
                    else:
                        if unit is None:
                            return None
                        pending.append(unit)
            for cell in self.cells.values():
                if cell not in known and -cell not in known:
                    return search(known.copy(), [-cell]) or search(known, [cell])
            return known

        values = search(set(), [TRUE, *goals])
        if values is None:
            return None
        return {
            ("pred", name, point): cell in values
            for (name, point), cell in self.cells.items()
        }
