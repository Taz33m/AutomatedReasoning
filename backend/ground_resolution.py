"""Construct a resolution refutation from a bounded set of ground instances.

Every instance is a consequence of a universal clause. The collected terms
need not name distinct objects or cover a model. Only a derivation of the
empty clause can settle the original problem.
"""

from collections import defaultdict
from itertools import combinations, product
from time import monotonic

from equations import equality_instances
from inference_engine import (
    MESSAGES,
    ProofStep,
    inputs,
    proof_slice,
    substitution_label,
)
from logic_parser import Clause, SizeLimit, Term
from verify_ground import verify_ground

MAX_INSTANCES = 20_000
MAX_TERMS = 32
MAX_LITERALS = 80_000
MAX_RESOLVENTS = 12_000
MAX_PROOF = 8192
MAX_DEPTH = 96


class Limit(Exception):
    pass


def constants(seeds):
    names = set()

    def collect(term):
        if term.type == "const":
            names.add(term)
        for arg in term.args:
            collect(arg)

    for seed in seeds:
        for lit in seed.clause.literals:
            for term in lit.terms:
                collect(term)
    return sorted(names, key=lambda term: term.name) or [Term("const", "$d")]


class GroundSearch:
    def __init__(self, seeds, limit, seconds=1.0):
        self.seeds = seeds
        self.limit = limit
        self.deadline = monotonic() + seconds
        self.atoms = {}
        self.assignment = None
        self.clauses = []
        self.origins = []
        self.seen = {}
        self.remaining = MAX_LITERALS
        self.term_budget = 500_000
        self.instantiations = 0
        self.nodes = 0
        self.initial = 0

    def check_time(self):
        if monotonic() >= self.deadline:
            raise TimeoutError

    def literal(self, lit):
        atom = lit.negate() if lit.negated else lit
        code = self.atoms.setdefault(atom, len(self.atoms) + 1)
        return -code if lit.negated else code

    def add(self, clause, origin):
        key = frozenset(clause)
        if key not in self.seen:
            self.remaining -= len(clause)
            if self.remaining < 0 or (
                self.initial and len(self.clauses) - self.initial >= MAX_RESOLVENTS
            ):
                raise SizeLimit
            self.seen[key] = len(self.clauses)
            self.clauses.append(clause)
            self.origins.append(origin)
        return self.seen[key]

    def instantiate(self, index, substitution):
        self.check_time()
        self.instantiations += 1
        if self.instantiations > MAX_INSTANCES:
            raise SizeLimit
        clause = self.seeds[index].clause.substitute(substitution)
        self.term_budget -= sum(t.weight for lit in clause.literals for t in lit.terms)
        if self.term_budget < 0:
            raise SizeLimit
        if not clause.tautological():
            self.add(tuple(map(self.literal, clause.literals)), (index, substitution))

    def instances(self, index, pools):
        for values in product(*pools.values()):
            self.instantiate(index, dict(zip(pools, values)))

    def ground(self):
        names = constants(self.seeds)
        if len(names) > MAX_TERMS:
            raise SizeLimit
        rules = {
            s.source: i for i, s in enumerate(self.seeds) if s.operation == "identity"
        }
        hints = equality_instances(self.seeds, rules, self.check_time) if rules else []
        if hints:
            for index, substitution in hints:
                self.instantiate(index, substitution)
        elif not rules:
            self.by_position(names)
        else:
            self.with_identity(names, rules)
        self.initial = len(self.clauses)

    def by_position(self, names):
        # When many Skolem names occur, try terms from the same predicate
        # position. Keep the two directions of an equivalence local. Include
        # one sample application of each function so its value can in turn
        # instantiate a universal variable.
        slots = defaultdict(dict)
        occurrences = []
        for i, seed in enumerate(self.seeds):
            literals = seed.clause.literals
            guard = next((lit for lit in literals if lit.predicate == "$case"), None)
            for lit in literals:
                for pos, term in enumerate(lit.terms):
                    key = guard, lit.predicate, pos
                    occurrences.append((i, term, key))
                    if term.type == "const":
                        slots[key][term] = None
        for _, term, key in occurrences:
            if term.type == "func":
                base = next(iter(slots[key]), names[0])
                sample = term.replace({v: base for v in term.get_variables()})
                slots[key][sample] = None
        candidates = defaultdict(dict)
        for i, term, key in occurrences:
            if term.type == "var" and slots[key]:
                candidates[i].setdefault(term.name, {}).update(slots[key])
        for i, seed in enumerate(self.seeds):
            variables = sorted(seed.clause.get_variables())
            self.instances(i, {v: candidates[i].get(v, names) for v in variables})

    def with_identity(self, names, rules):
        # Function applications already present in the problem suggest
        # which witnesses to try together in multi-variable clauses.
        clusters = []
        for seed in self.seeds:
            for lit in seed.clause.literals:
                for term in lit.terms:
                    if term.args and not term.get_variables():
                        group = constants([seed])
                        if len(group) > 1 and group not in clusters:
                            clusters.append(group)
        for i, seed in enumerate(self.seeds):
            if seed.operation == "identity":
                continue
            variables = sorted(seed.clause.get_variables())
            groups = clusters if len(clusters) > 1 and len(variables) > 1 else [names]
            for pool in groups:
                self.instances(i, dict.fromkeys(variables, pool))

        # Collect the compound subterms actually mentioned by the instances.
        terms = set()

        def collect(term):
            if term.args and term not in terms:
                terms.add(term)
                for arg in term.args:
                    collect(arg)

        for atom in self.atoms:
            for term in atom.terms:
                collect(term)
        functions = sorted(terms, key=str)

        # Extend unary constraints (for instance a list of all possible
        # values) to shallow applications without expanding f(f(...)) forever.
        for i, seed in enumerate(self.seeds):
            clause = seed.clause
            variables = sorted(clause.get_variables())
            if seed.operation == "identity":
                if len(clause.literals) == 3 and clause.literals[1].predicate != "=":
                    self.instances(i, dict.fromkeys(variables, names))
            elif len(variables) == 1 and len(clause.literals) > 1:
                self.instances(
                    i, {variables[0]: [t for t in functions if t.depth == 2]}
                )

        # A witness f(a) may be equal to any named value. Carry the
        # equality through its predicate position in both directions.
        for atom in list(self.atoms):
            if atom.predicate == "=":
                continue
            for pos, term in enumerate(atom.terms):
                if term.depth != 2:
                    continue
                index = rules.get(substitution_label(atom.predicate, pos))
                if index is None:
                    continue
                fixed = {f"u{j}": t for j, t in enumerate(atom.terms) if j != pos}
                for name in names:
                    self.instantiate(index, dict(fixed, x=term, y=name))
                    self.instantiate(index, dict(fixed, x=name, y=term))

        # Two applications that differ at just one argument give a useful
        # instance of the corresponding substitution rule.
        positions = defaultdict(list)
        for term in functions:
            for pos, arg in enumerate(term.args):
                others = term.args[:pos] + term.args[pos + 1 :]
                positions[term.name, pos, others].append(arg)
        for (name, pos, others), args in positions.items():
            index = rules.get(substitution_label(name, pos))
            if index is not None:
                fixed = {f"u{j + (j >= pos)}": t for j, t in enumerate(others)}
                for x, y in combinations(args, 2):
                    self.instantiate(index, dict(fixed, x=x, y=y))

        # Try short chains of equalities through named terms. These are
        # ordinary instances of the identity axioms, never assumed facts.
        neighbors = defaultdict(dict)
        for atom in list(self.atoms):
            if atom.predicate == "=":
                a, b = atom.terms
                neighbors[a][b] = neighbors[b][a] = None
        for a, near in neighbors.items():
            for b in near:
                self.instantiate(rules["Symmetry"], {"x": a, "y": b})
        for x in names:
            self.instantiate(rules["Reflexivity"], {"x": x})
        transitive = rules["Transitivity"]
        for a, near in neighbors.items():
            for b in near:
                if a == b:
                    continue
                for x in names:
                    if x != a and x != b and (x in near or x in neighbors[b]):
                        self.instantiate(transitive, {"x": x, "y": a, "z": b})
        for a, near in neighbors.items():
            for b in near:
                if a != b and a.depth == b.depth == 2:
                    for x in names:
                        self.instantiate(transitive, {"x": a, "y": x, "z": b})

    def resolve(self, left, right, pivot):
        # Only combine conflicts with opposite ground literals. As the other
        # literals are all false under one assignment, this cannot be a tautology.
        a, b = self.clauses[left], self.clauses[right]
        if pivot not in a or -pivot not in b:
            raise ValueError("Invalid ground pivot")
        rest = tuple(dict.fromkeys(x for x in a + b if abs(x) != abs(pivot)))
        return self.add(rest, (left, right, pivot))

    def search(self, known, depth=0):
        """Return a clause falsified by the decisions on entry, or no proof."""
        if self.nodes >= self.limit:
            raise Limit
        if depth > MAX_DEPTH:
            raise SizeLimit
        self.nodes += 1
        forced = []
        while True:
            self.check_time()
            before = len(forced)
            shortest = None
            pivot = None
            for i in range(self.initial):
                clause = self.clauses[i]
                if any(lit in known for lit in clause):
                    continue
                free = [lit for lit in clause if -lit not in known]
                if not free:
                    conflict = i
                    break
                if len(free) == 1:
                    known.add(free[0])
                    forced.append((free[0], i))
                elif shortest is None or len(free) <= shortest:
                    # Prefer the earliest atom (by creation order) among all
                    # shortest unresolved clauses. This is deterministic.
                    candidate = min(map(abs, free))
                    if shortest is None or len(free) < shortest or candidate < pivot:
                        pivot = candidate
                        shortest = len(free)
            else:
                if len(forced) != before:
                    continue
                if shortest is None:
                    self.assignment = known
                    return None
                # Find a refutation under each value of one unresolved atom.
                left = self.search(known | {-pivot}, depth + 1)
                if left is None:
                    return None
                if pivot not in self.clauses[left]:
                    conflict = left
                    break
                right = self.search(known | {pivot}, depth + 1)
                if right is None:
                    return None
                if -pivot in self.clauses[right]:
                    conflict = self.resolve(left, right, pivot)
                else:
                    conflict = right
            break
        # Discharge implications in reverse assignment order. Decisions have
        # no premise and are eliminated only by resolving the sibling conflicts.
        for lit, reason in reversed(forced):
            if -lit in self.clauses[conflict]:
                conflict = self.resolve(conflict, reason, -lit)
        return conflict

    def proof(self, last):
        if self.clauses[last]:
            raise ValueError("Ground refutation must end at the empty clause")
        needed = {last}
        for index in range(last, -1, -1):
            origin = self.origins[index]
            if index in needed and len(origin) == 3:
                needed.update(origin[:2])
        atoms = list(self.atoms)
        steps = list(self.seeds)
        parents = {}
        for index in sorted(needed):
            self.check_time()
            origin = self.origins[index]
            if len(origin) == 2:
                seed, sub = origin
                if not sub:
                    parents[index] = seed
                    continue
                first = steps[seed]
                step = ProofStep(
                    first.clause.substitute(sub),
                    "instance",
                    seed,
                    substitutions=sub,
                    support=first.support,
                )
            else:
                left, right, code = origin
                p, q = parents[left], parents[right]
                pivot = atoms[abs(code) - 1]
                if code < 0:
                    pivot = pivot.negate()
                pair = str(pivot), str(pivot.negate())
                rest = tuple(lit for lit in steps[p].clause.literals if lit != pivot)
                rest += tuple(
                    lit for lit in steps[q].clause.literals if lit != pivot.negate()
                )
                step = ProofStep(
                    Clause(rest),
                    "resolution",
                    p,
                    q,
                    pivots=pair,
                    resolved_pivots=pair,
                    support=steps[p].support or steps[q].support,
                )
            parents[index] = len(steps)
            steps.append(step)
            if len(steps) > MAX_PROOF:
                raise SizeLimit
        return proof_slice(steps[: parents[last] + 1])

    def run(self):
        self.ground()
        root = self.search(set())
        return None if root is None else self.proof(root)


def try_ground(axioms, hypothesis, limit, attempts, *, on_candidate=None):
    """Append one bounded attempt. A satisfying assignment has no FOL verdict."""
    search = GroundSearch(inputs(axioms, hypothesis), limit)
    steps = None
    try:
        steps = search.run()
        reason = "exhausted"
        if search.assignment is not None and on_candidate is not None:
            facts = [a for a, code in search.atoms.items() if code in search.assignment]
            on_candidate(constants(search.seeds), facts)
        if steps and not verify_ground(
            axioms, hypothesis, [s.as_dict() for s in steps]
        ):
            steps = None
            reason = "unverified"
        if steps:
            reason = "refutation" if steps[-1].support else "inconsistent_axioms"
    except SizeLimit:
        reason = "size_limit"
    except TimeoutError:
        reason = "time_limit"
    except Limit:
        reason = "iteration_limit"
    stats = {
        "iterations": search.nodes,
        "clauses_generated": len(search.clauses),
        "max_clause_size": max((len(c) for c in search.clauses), default=0),
        "heuristic_used": "ground_resolution",
    }
    attempts.append({"strategy": "ground_resolution", "reason": reason, **stats})
    if steps is None:
        return None
    lines = ["PROVED · ground_resolution", MESSAGES[reason], ""]
    lines.extend(f"{i}. {step}" for i, step in enumerate(steps, 1))
    return {
        "proved": True,
        "status": "proved",
        "reason": reason,
        "steps": steps,
        "ground_proof": {"axioms": axioms, "hypothesis": hypothesis},
        "strategy": "ground_resolution",
        "trace": "\n".join(lines),
        "message": MESSAGES[reason],
        "statistics": stats,
        "attempts": attempts,
    }
