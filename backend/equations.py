"""Select ground instances by congruence closure, retaining reasons for merges.

A path through the equality forest is a hint for ground resolution. It never
decides a question. Every edge must still be derived from an input equality
or from the ordinary identity rules, and the resulting proof must replay.
"""

from collections import defaultdict
from itertools import combinations, product

from inference_engine import substitution_label
from logic_parser import SizeLimit, Term

MAX_EQUATIONS = 4096
MAX_TERMS = 8192
MAX_PASSES = 24
MAX_HINTS = 2048


class Closure:
    def __init__(self, rules, check_time):
        self.rules = rules
        self.check_time = check_time
        self.parent = {}
        self.edges = defaultdict(list)
        self.explained = set()
        self.instances = []

    def record(self, term):
        if term not in self.parent:
            for child in term.args:
                self.record(child)
            if len(self.parent) >= MAX_TERMS:
                raise SizeLimit
            self.parent[term] = term

    def root(self, term):
        while term != self.parent[term]:
            self.parent[term] = self.parent[self.parent[term]]
            term = self.parent[term]
        return term

    def merge(self, a, b, source=None):
        x, y = self.root(a), self.root(b)
        if x == y:
            return False
        self.parent[x] = y
        # Keep a separate tree on the original terms. Path compression
        # may change the representatives, but never the evidence.
        self.edges[a].append((b, source, False))
        self.edges[b].append((a, source, True))
        return True

    def close(self):
        for _ in range(MAX_PASSES):
            changed = False
            seen = {}
            for i, term in enumerate(self.parent):
                if i % 128 == 0:
                    self.check_time()
                # Skolem functions have no user-signature substitution rule.
                if term.args and not term.name.startswith("$"):
                    key = term.name, tuple(map(self.root, term.args))
                    if key in seen:
                        changed |= self.merge(term, seen[key])
                    else:
                        seen[key] = term
            self.check_time()
            if not changed:
                break

    def path(self, a, b):
        pending, previous = [a], {a: None}
        while b not in previous:
            self.check_time()
            term = pending.pop()
            for other, source, reverse in self.edges[term]:
                if other not in previous:
                    previous[other] = term, source, reverse
                    pending.append(other)
        path = []
        while b != a:
            term, source, reverse = previous[b]
            path.append((term, b, source, reverse))
            b = term
        return reversed(path)

    def emit(self, index, bindings):
        if len(self.instances) >= MAX_HINTS:
            raise SizeLimit
        self.instances.append((index, bindings))

    def chain(self, a, b, c):
        if a != b:
            self.emit(self.rules["Transitivity"], {"x": a, "y": b, "z": c})

    def explain(self, a, b, depth=0):
        self.check_time()
        if depth > 64:
            raise SizeLimit
        if (a, b) in self.explained:
            return
        if a == b:
            self.emit(self.rules["Reflexivity"], {"x": a})
        for left, right, source, reverse in self.path(a, b):
            if source is not None:
                self.emit(*source)
                if reverse:
                    self.emit(self.rules["Symmetry"], {"x": right, "y": left})
            else:
                # Matching signatures were joined after the corresponding
                # arguments. Each argument path thus uses only earlier edges.
                current = left
                for pos, (x, y) in enumerate(zip(left.args, right.args)):
                    if x == y:
                        continue
                    self.explain(x, y, depth + 1)
                    args = list(current.args)
                    fixed = {f"u{i}": t for i, t in enumerate(args) if i != pos}
                    rule = self.rules[substitution_label(left.name, pos)]
                    self.emit(rule, dict(fixed, x=x, y=y))
                    args[pos] = y
                    after = Term("func", left.name, tuple(args))
                    self.chain(left, current, after)
                    current = after
            self.chain(a, left, right)
        self.explained.add((a, b))


def equality_instances(seeds, rules, check_time):
    """Try universal equations at terms already present in ground constraints."""
    equations, denials = [], []
    pool = set()

    def collect(term):
        if not term.get_variables():
            pool.add(term)
        for child in term.args:
            collect(child)

    for i, seed in enumerate(seeds):
        if seed.operation == "identity" or len(seed.clause.literals) != 1:
            continue
        (lit,) = seed.clause.literals
        if lit.predicate != "=":
            continue
        variables = sorted(lit.get_variables())
        if lit.negated:
            if variables:
                continue
            denials.append((i, lit.terms))
        else:
            equations.append((i, variables, lit.terms))
        for term in lit.terms:
            collect(term)
    if not denials or not equations or not any(t.args for t in pool):
        return []
    terms = sorted(pool, key=lambda t: (t.weight, str(t)))
    leaves = [t for t in terms if not t.args]
    applications = [t for t in terms if t.depth == 2]
    unary = [t for t in terms if t.args]
    closure = Closure(rules, check_time)
    tried = 0
    try:
        for _, (a, b) in denials:
            closure.record(a)
            closure.record(b)
        # Start with constants. Expand one or two positions at a time.
        # A one-variable law can use every nested term in the input,
        # with no Cartesian product. Other laws use shallow applications.
        # Generated terms never feed back into the pool.
        for width in range(3):
            for i, variables, pair in equations:
                for expanded in combinations(variables, width):
                    compounds = unary if len(variables) == 1 else applications
                    pools = [compounds if v in expanded else leaves for v in variables]
                    for values in product(*pools):
                        check_time()
                        if tried >= MAX_EQUATIONS:
                            raise SizeLimit
                        tried += 1
                        sub = dict(zip(variables, values))
                        a, b = (t.replace(sub) for t in pair)
                        closure.record(a)
                        closure.record(b)
                        closure.merge(a, b, (i, sub))
            closure.close()
            for i, (a, b) in denials:
                if closure.root(a) == closure.root(b):
                    closure.explain(a, b)
                    closure.emit(i, {})
                    return closure.instances
    except SizeLimit:
        # The ordinary ground strategy may still succeed.
        return []
    return []
