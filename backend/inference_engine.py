"""Bounded resolution refutation. Only a derivation of □ counts as success."""

from collections import deque
from dataclasses import dataclass, field, replace
from heapq import heappop, heappush
from time import monotonic

from logic_parser import (
    Clause,
    FormulaError,
    Grammar,
    Literal,
    LogicParser,
    SizeLimit,
    Term,
)
from unification import Unification

STRATEGIES = (
    "unit_preference",
    "size_weight",
    "breadth_first",
    "set_of_support",
    "literal_selection",
)
MAX_AXIOMS = 24
MAX_ITERATIONS = 1000
MAX_CLAUSES = 384
MESSAGES = {
    "refutation": "The axioms and the negated hypothesis lead to a contradiction.",
    "inconsistent_axioms": "The axioms alone contradict each other. In classical logic, any hypothesis follows.",
    "exhausted": "Search finished without a contradiction. This does not establish that the hypothesis is false.",
    "iteration_limit": "The iteration limit was reached. The hypothesis remains undecided.",
    "size_limit": "The formula expansion or search exceeded the size limit. Try a smaller problem.",
    "time_limit": "Search reached its time limit. The hypothesis remains undecided.",
}


@dataclass
class ProofStep:
    clause: Clause
    operation: str
    parent1_idx: int | None = None
    parent2_idx: int | None = None
    substitutions: dict[str, Term] = field(default_factory=dict)
    pivots: tuple[str, ...] = ()
    renaming: dict[str, Term] = field(default_factory=dict)
    resolved_pivots: tuple[str, ...] = ()
    axiom_index: int | None = None
    source: str | None = None
    support: bool = False

    def as_dict(self):
        return {
            "clause": str(self.clause),
            "operation": self.operation,
            "parent1": self.parent1_idx,
            "parent2": self.parent2_idx,
            "substitutions": {k: str(v) for k, v in self.substitutions.items()},
            "renaming": {k: str(v) for k, v in self.renaming.items()},
            "pivots": self.pivots,
            "resolved_pivots": self.resolved_pivots,
            "axiom_index": self.axiom_index,
            "source": self.source,
        }

    def __str__(self):
        if self.operation == "axiom":
            return f"Axiom {self.axiom_index + 1} ({self.source}) → {self.clause}"
        if self.operation == "identity":
            return f"Identity ({self.source}) → {self.clause}"
        if self.operation == "negated_goal":
            return f"Negated hypothesis ¬({self.source}) → {self.clause}"
        parents = str(self.parent1_idx + 1)
        if self.parent2_idx is not None:
            parents += f", {self.parent2_idx + 1}"
        details = []
        for label, bindings in (
            ("rename second", self.renaming),
            ("substitute", self.substitutions),
        ):
            if bindings:
                details.append(
                    label + " " + ", ".join(f"{k} ↦ {v}" for k, v in bindings.items())
                )
        if self.pivots:
            details.append(" and ".join(self.resolved_pivots or self.pivots))
        return f"{self.operation.title()} ({parents}) [{', '.join(details)}] → {self.clause}"


def parse_problem(axioms: list[str], hypothesis: str):
    """Validate the entire problem before attempting an expansion or proof."""
    if not isinstance(axioms, list) or len(axioms) > MAX_AXIOMS:
        raise FormulaError(f"Provide an array of up to {MAX_AXIOMS} axioms.")
    formulas, arities, constants = [], {}, set()
    for i, text in enumerate([*axioms, hypothesis]):
        try:
            grammar = Grammar(text)
            formulas.append(grammar.parse())
            constants.update(grammar.constants)
            for name, count in grammar.arities.items():
                if arities.setdefault(name, count) != count:
                    raise FormulaError(
                        f"Use {arities[name]} arguments for {name} throughout."
                    )
        except FormulaError as exc:
            exc.field = "hypothesis" if i == len(axioms) else f"axioms.{i}"
            raise

    return formulas, arities, constants


def substitution_label(name, position):
    return f"Substitution in {name}, argument {position + 1}"


def identity_rules(arities):
    """The equivalence and congruence axioms for the problem's signature."""
    x, y, z = (Term("var", s) for s in "xyz")

    def eq(a, b):
        return Literal("=", (a, b))

    def rule(name, *literals):
        return ProofStep(Clause(literals), "identity", source=name)

    yield rule("Reflexivity", eq(x, x))
    yield rule("Symmetry", eq(x, y).negate(), eq(y, x))
    yield rule("Transitivity", eq(x, y).negate(), eq(y, z).negate(), eq(x, z))
    for name, arity in arities.items():
        args = [Term("var", f"u{i}") for i in range(arity)]
        for i in range(arity):
            first = tuple(args[:i] + [x] + args[i + 1 :])
            second = tuple(args[:i] + [y] + args[i + 1 :])
            if name[0].isupper():
                consequence = (Literal(name, first, True), Literal(name, second))
            else:
                consequence = (
                    eq(Term("func", name, first), Term("func", name, second)),
                )
            yield rule(
                substitution_label(name, i),
                eq(x, y).negate(),
                *consequence,
            )


CASE = Literal("$case", ())


def goal_clauses(parser, formula):
    """Negating a closed equivalence requires one side true and the other false.

    A fresh proposition selects the direction. Resolve its two unit consequences
    only at the end, keeping both derivations in the same replayable proof.
    """
    body, binders = formula, []
    while body[0] == "forall":
        binders.append(body[1])
        body = body[2]
    if body[0] != "iff":
        yield from parser.convert(formula, negate=True)
        return
    _, left, right = body
    for guard, positive, negative in (
        (CASE.negate(), left, right),
        (CASE, right, left),
    ):
        # Keep each pair of operands in one scope, with a common
        # counterexample tuple for this direction of the implication.
        direction = ("implies", positive, negative)
        for name in reversed(binders):
            direction = ("forall", name, direction)
        for clause in parser.convert(direction, negate=True):
            yield Clause((*clause.literals, guard))


def inputs(axioms: list[str], hypothesis: str) -> list[ProofStep]:
    formulas, arities, _ = parse_problem(axioms, hypothesis)
    parser = LogicParser()
    seeds = []
    for i, formula in enumerate(formulas):
        goal = i == len(axioms)
        clauses = goal_clauses(parser, formula) if goal else parser.convert(formula)
        for clause in clauses:
            seeds.append(
                ProofStep(
                    clause,
                    "negated_goal" if goal else "axiom",
                    axiom_index=None if goal else i,
                    source=hypothesis if goal else axioms[i],
                    support=goal,
                )
            )
        if len(seeds) > MAX_CLAUSES:
            raise SizeLimit
    if any(lit.predicate == "=" for step in seeds for lit in step.clause.literals):
        for rule in identity_rules(arities):
            if len(seeds) >= MAX_CLAUSES:
                raise SizeLimit
            seeds.append(rule)
    return seeds


def selected_pivot(literals):
    """Limit branching before trying to unify a pair of clauses."""
    if CASE in literals or CASE.negate() in literals:
        # Within a direction of an equivalence, try to instantiate the
        # broadest literal first. The selector itself is resolved last.
        return max(
            (lit for lit in literals if lit.predicate != "$case"),
            key=lambda lit: (
                len(lit.get_variables()),
                sum(t.weight for t in lit.terms),
            ),
            default=None,
        )
    # Otherwise resolve a specific negative premise first. A positive
    # clause can supply any of its literals to satisfy that premise.
    return min(
        (lit for lit in reversed(literals) if lit.negated),
        key=lambda lit: len(lit.get_variables()),
        default=None,
    )


def resolve(first: Clause, second: Clause, i: int, j: int, *, select=False):
    """Resolve one complementary pair at a time, after making scopes disjoint."""
    if (len(first.literals) > 1 or len(second.literals) > 1) and (
        (CASE in first.literals and CASE.negate() in second.literals)
        or (CASE.negate() in first.literals and CASE in second.literals)
    ):
        return
    left, right, renaming = Unification.standardize_apart(
        first.literals, second.literals
    )
    first_pivot = selected_pivot(left) if select else None
    second_pivot = selected_pivot(right) if select else None
    for a, x in enumerate(left):
        if first_pivot is not None and x != first_pivot:
            continue
        for b, y in enumerate(right):
            if second_pivot is not None and y != second_pivot:
                continue
            sub = Unification.unify_literals(x, y)
            if sub is None:
                continue
            rest = left[:a] + left[a + 1 :] + right[:b] + right[b + 1 :]
            clause = Clause(tuple(lit.substitute(sub) for lit in rest))
            yield ProofStep(
                clause,
                "resolution",
                i,
                j,
                substitutions=sub,
                pivots=(str(x), str(y)),
                renaming=renaming,
                resolved_pivots=(str(x.substitute(sub)), str(y.substitute(sub))),
            )


def factor(clause: Clause, i: int):
    """Two unifiable literals of the same sign can collapse to one."""
    for a, x in enumerate(clause.literals):
        for y in clause.literals[a + 1 :]:
            sub = Unification.unify_literals(x, y.negate())
            if sub is not None:
                yield ProofStep(
                    clause.substitute(sub),
                    "factoring",
                    i,
                    substitutions=sub,
                    pivots=(str(x), str(y)),
                )


def proof_slice(steps: list[ProofStep]) -> list[ProofStep]:
    """Retain only ancestors of □ and remap their indices in creation order."""
    keep = {len(steps) - 1}
    for i in reversed(range(len(steps))):
        if i in keep:
            for parent in (steps[i].parent1_idx, steps[i].parent2_idx):
                if parent is not None:
                    keep.add(parent)
    indices = {old: new for new, old in enumerate(sorted(keep))}
    return [
        replace(
            steps[i],
            parent1_idx=indices.get(steps[i].parent1_idx),
            parent2_idx=indices.get(steps[i].parent2_idx),
        )
        for i in indices
    ]


class InferenceEngine:
    """A given-clause search. All references are indices in one ordered log."""

    def __init__(self, heuristic: str = "breadth_first"):
        if heuristic not in STRATEGIES:
            raise FormulaError("Select a supported search strategy.", field="strategy")
        self.heuristic = heuristic
        self.max_iterations = MAX_ITERATIONS
        self.max_seconds = 1.0
        self._reset()

    def _reset(self):
        self.proof_steps: list[ProofStep] = []
        self._seen: set[Clause] = set()
        self._facts: set[Literal] = set()
        self._wide: set[int] = set()
        self._queue: list[tuple[int, int]] = []
        self._units: dict[tuple[str, bool], list[int]] = {}
        self.iteration_count = 0
        self.generated = 0
        self.max_clause_size = 0
        self.status = "unknown"
        self.reason = None

    def prove(self, axioms: list[str], hypothesis: str):
        self._reset()
        self._deadline = monotonic() + self.max_seconds
        try:
            self.reason = self._search(inputs(axioms, hypothesis))
        except SizeLimit:
            self.reason = "size_limit"
        except TimeoutError:
            self.reason = "time_limit"
        proved = self.reason in ("refutation", "inconsistent_axioms")
        if proved:
            self.status = "proved"
            self.proof_steps = proof_slice(self.proof_steps)
        return proved, MESSAGES[self.reason], self.proof_steps

    def _priority(self, step: ProofStep):
        if self.heuristic == "unit_preference":
            # Defer deeply nested terms so that generating f(f(...)) units
            # cannot permanently starve the non-unit clauses.
            body = [lit for lit in step.clause.literals if lit.predicate != "$case"]
            if any(t.depth > 2 for lit in body for t in lit.terms):
                return 2
            if len(body) <= 1:
                return 0
            # Prefer concrete, unconditional facts to general rules.
            if (
                len(body) == len(step.clause.literals)
                and not step.clause.get_variables()
            ):
                return 1
            return 2
        if self.heuristic in ("size_weight", "literal_selection"):
            return sum(
                1 + sum(t.weight for t in lit.terms)
                for lit in step.clause.literals
                if lit.predicate != "$case"
            )
        if self.heuristic == "set_of_support":
            return int(not step.support)
        return 0

    def _check_time(self):
        if monotonic() >= self._deadline:
            raise TimeoutError

    def _add(self, step: ProofStep):
        self._check_time()
        clause = step.clause
        if self._facts.intersection(clause.literals):
            return None
        reflexive = any(
            lit.predicate == "=" and not lit.negated and lit.terms[0] == lit.terms[1]
            for lit in clause.literals
        )
        if clause.tautological() or (reflexive and step.operation != "identity"):
            return None
        # Normalize names for deduplication only. Keep original names in the
        # trace so that substitutions can be replayed against parent clauses.
        names = sorted(clause.get_variables())
        key = clause.substitute(
            {name: Term("var", f"v{i}") for i, name in enumerate(names)}
        )
        if key in self._seen:
            return None
        if len(self.proof_steps) >= MAX_CLAUSES:
            raise SizeLimit
        self._seen.add(key)
        if step.parent1_idx is not None:
            step.support = self.proof_steps[step.parent1_idx].support
            if step.parent2_idx is not None:
                step.support |= self.proof_steps[step.parent2_idx].support
        self.proof_steps.append(step)
        self.generated += 1
        self.max_clause_size = max(self.max_clause_size, len(clause.literals))
        if clause.is_empty():
            return "refutation" if step.support else "inconsistent_axioms"
        index = len(self.proof_steps) - 1
        # Close complementary unit clauses immediately, even when one would
        # otherwise wait behind many larger clauses in a breadth-first queue.
        if len(clause.literals) == 1:
            self._facts.add(clause.literals[0])
        body = [lit for lit in clause.literals if lit.predicate != "$case"]
        if self.heuristic == "unit_preference" and len(body) > 2:
            self._wide.add(index)
        if len(body) <= 1:
            literal = (body or clause.literals)[0]
            for other in self._units.get((literal.predicate, not literal.negated), []):
                for consequence in resolve(
                    self.proof_steps[other].clause, clause, other, index
                ):
                    if reason := self._add(consequence):
                        return reason
            self._units.setdefault((literal.predicate, literal.negated), []).append(
                index
            )
        heappush(self._queue, (self._priority(step), index))
        return None

    def _resolve_pair(self, j, i):
        first, second = self.proof_steps[j], self.proof_steps[i]
        for step in resolve(
            first.clause,
            second.clause,
            j,
            i,
            select=self.heuristic == "literal_selection",
        ):
            if reason := self._add(step):
                return reason
        return None

    def _search(self, seeds):
        for seed in seeds:
            if reason := self._add(seed):
                return reason
        # Only pair a given clause with active (already selected) clauses,
        # including a fresh copy of itself. For set of support, start with
        # axioms active, then allow unrestricted search if support runs out.
        active = [
            i for i, s in enumerate(self.proof_steps) if s.operation == "identity"
        ]
        if self.heuristic == "set_of_support":
            active = [i for i, s in enumerate(self.proof_steps) if not s.support]
        # Resolving two wide clauses can produce an even wider clause.
        # Save those pairs by index and revisit them when shorter inferences
        # dry up. The case selector is a guard, not part of the clause body.
        deferred = deque()
        while self._queue or deferred:
            if self.iteration_count >= self.max_iterations:
                return "iteration_limit"
            self._check_time()
            self.iteration_count += 1
            if not self._queue:
                if reason := self._resolve_pair(*deferred.popleft()):
                    return reason
                continue
            _, i = heappop(self._queue)
            current = self.proof_steps[i]
            if len(current.clause.literals) > 1 and self._facts.intersection(
                current.clause.literals
            ):
                continue
            if current.operation == "identity":
                # Background rules only interact with the problem. Combining
                # them with one another can exhaust the budget on identities.
                continue
            for step in factor(current.clause, i):
                if reason := self._add(step):
                    return reason
            if i not in active:
                active.append(i)
            for j in active:
                self._check_time()
                other = self.proof_steps[j]
                if not any(
                    a.predicate == b.predicate and a.negated != b.negated
                    for a in current.clause.literals
                    for b in other.clause.literals
                ):
                    continue
                # First use the problem's own facts. General equality
                # axioms can generate many larger clauses before a single
                # useful substitution. Reflexivity remains immediately active.
                defer_identity = (
                    self.heuristic in ("set_of_support", "literal_selection")
                    and other.operation == "identity"
                    and len(other.clause.literals) > 1
                    and (
                        len(current.clause.literals) > 1
                        or current.clause.literals[0].predicate != "="
                    )
                )
                if defer_identity or (i in self._wide and j in self._wide):
                    deferred.append((j, i))
                elif reason := self._resolve_pair(j, i):
                    return reason
        return "exhausted"

    def get_statistics(self):
        return {
            "iterations": self.iteration_count,
            "clauses_generated": self.generated,
            "max_clause_size": self.max_clause_size,
            "heuristic_used": self.heuristic,
        }

    def get_proof_trace(self):
        lines = [f"{self.status.upper()} · {self.heuristic}", MESSAGES[self.reason], ""]
        if any(
            CASE in s.clause.literals or CASE.negate() in s.clause.literals
            for s in self.proof_steps
        ):
            lines.append(
                "$case chooses left true, right false. Its negation chooses the reverse."
            )
        lines.extend(f"{i}. {step}" for i, step in enumerate(self.proof_steps, 1))
        lines.append(
            f"\n{self.iteration_count} iterations · {self.generated} clauses generated"
        )
        return "\n".join(lines)

    def result(self):
        return {
            "proved": self.status == "proved",
            "status": self.status,
            "reason": self.reason,
            "message": MESSAGES[self.reason],
            "strategy": self.heuristic,
            "steps": self.proof_steps,
            "statistics": self.get_statistics(),
            "trace": self.get_proof_trace(),
        }


class HybridProver:
    """Try other strategies when a budget interrupts the search."""

    def prove(
        self,
        axioms,
        hypothesis,
        timeout_per_strategy=MAX_ITERATIONS,
        *,
        on_candidate=None,
    ):
        attempts = []
        for strategy in STRATEGIES:
            engine = InferenceEngine(strategy)
            engine.max_iterations = (
                timeout_per_strategy  # historical name, measured in iterations
            )
            engine.prove(axioms, hypothesis)
            attempts.append(
                {
                    "strategy": strategy,
                    "reason": engine.reason,
                    **engine.get_statistics(),
                }
            )
            if (
                engine.status == "proved"
                or engine.reason == "exhausted"
                or not engine.generated
            ):
                break
        # Exhausting a small set of ground instances can never disprove
        # entailment. Keep the original diagnostic if no proof is found.
        if engine.status != "proved" and engine.generated:
            from ground_resolution import try_ground

            result = try_ground(
                axioms,
                hypothesis,
                timeout_per_strategy,
                attempts,
                on_candidate=on_candidate,
            )
            if result is not None:
                return result
        return {**engine.result(), "attempts": attempts}
