"""Find small countermodels. Search clauses, then check the original formulas."""

from itertools import product

import relational
import table_search
from inference_engine import (
    MAX_CLAUSES,
    MAX_ITERATIONS,
    HybridProver,
    InferenceEngine,
    parse_problem,
)
from logic_parser import LogicParser, SizeLimit
from verify_model import DOMAIN_SIZES, MAX_ENTRIES, verify_model

MAX_WORK = 100_000


class SearchLimit(Exception):
    pass


class Search:
    """Assign only the ground cells needed to evaluate the clauses so far.

    Every clause is implicitly universal. A false ground instance rules out
    every extension of the current assignment. Unread cells can be completed
    arbitrarily after every instance already has a true literal.
    """

    def __init__(self, clauses, size):
        self.domain = range(size)
        self.clauses = [(c, sorted(c.get_variables())) for c in clauses]
        # Order ground facts by the last name they need, numbering names
        # on first appearance. Check all constraints on A, B and C before
        # assigning D, so a bad alias cannot multiply into many branches.
        names = {}

        def priority(item):
            clause, variables = item
            rank = float("inf")
            if len(clause.literals) == 1 and not variables:
                terms = clause.literals[0].terms
                if all(t.type == "const" for t in terms):
                    rank = max(
                        (names.setdefault(t.name, len(names)) for t in terms),
                        default=-1,
                    )
            return len(clause.literals), len(variables), rank

        self.clauses.sort(key=priority)
        self.work = MAX_WORK
        self.cells = {}

    def read(self, kind, name, args, env):
        self.work -= 1
        if self.work < 0:
            raise SearchLimit
        if kind == "var":
            return env[name]
        # Avoid a generator allocation for each nested term and skip
        # building a table key altogether for equality.
        point = [self.read(a.type, a.name, a.args, env) for a in args]
        if name == "=":
            return point[0] == point[1]
        return self.cells[kind, name, tuple(point)]

    def instances(self, start, offset):
        for index in range(start, len(self.clauses)):
            clause, variables = self.clauses[index]
            for row in range(offset, len(self.domain) ** len(variables)):
                env, rest = {}, row
                for var in reversed(variables):
                    rest, env[var] = divmod(rest, len(self.domain))
                yield index, row, clause, env
            offset = 0

    def solve(self, start=0, offset=0, used=0):
        # Earlier instances are already true under the parent assignment.
        # Look for forced predicates before guessing the next truth value.
        guess = None
        for index, row, clause, env in self.instances(start, offset):
            # A deferred guess leaves its row open. Resume there after
            # every assignment, even if a later row forced the value.
            resume = guess[:2] if guess is not None else (index, row)
            first = None
            for literal in clause.literals:
                try:
                    if (
                        self.read("pred", literal.predicate, literal.terms, env)
                        != literal.negated
                    ):
                        break
                except KeyError as missing:
                    (key,) = missing.args
                    if key[0] != "pred":
                        # A term must have a value before we know the affected
                        # predicate cell. A prior unresolved row still needs checking.
                        return self.branch(key, used, *resume)
                    if first is not None:
                        if guess is None:
                            guess = index, row, first[0]
                        break
                    first = key, not literal.negated
            else:
                if first is None:
                    return False
                # This is the only possible way to satisfy the clause.
                key, value = first
                return self.branch(key, used, *resume, forced=value)
        if guess is None:
            return True
        index, row, key = guess
        return self.branch(key, used, index, row)

    def branch(self, key, used, index, row, forced=None):
        if len(self.cells) >= 256:
            raise SearchLimit
        kind, _, args = key
        # All object labels beyond the highest label used in assigned
        # cells and the current arguments are interchangeable.
        used = max(used, max(args, default=-1) + 1)
        if kind == "pred":
            choices = (False, True) if forced is None else (forced,)
        else:
            choices = self.domain[: used + 1]
            if kind == "const":
                # Try distinct witnesses before merging names. Aliases are
                # still explored on backtracking.
                choices = reversed(choices)
        for value in choices:
            self.cells[key] = value
            seen = used if kind == "pred" else max(used, value + 1)
            if self.solve(index, row, seen):
                return True
        del self.cells[key]
        return False

    def export(self, arities, constants):
        # Use the original signature, including symbols eliminated by CNF.
        model = {
            "size": len(self.domain),
            "constants": {
                c: self.cells.get(("const", c, ()), 0) for c in sorted(constants)
            },
            "functions": [],
            "predicates": [],
        }
        for name, arity in sorted(arities.items()):
            predicate = name[0].isupper()
            kind = "pred" if predicate else "func"
            values = [
                self.cells.get((kind, name, args), False if predicate else 0)
                for args in product(self.domain, repeat=arity)
            ]
            model["predicates" if predicate else "functions"].append(
                {"name": name, "arity": arity, "values": values}
            )
        return model


def fits_table(size, arities, constants):
    return len(constants) + sum(size**n for n in arities.values()) <= MAX_ENTRIES


def ground_candidate(axioms, hypothesis, names, facts):
    """Try a finite interpretation of the positive facts in a ground assignment.

    The instances can omit constraints. Even the chosen equality classes may
    be incomplete. Only evaluation of the original input can accept a model.
    """
    parent = {}

    def root(t):
        while t in parent:
            parent[t] = parent.get(parent[t], parent[t])
            t = parent[t]
        return t

    for atom in facts:
        if atom.predicate == "=":
            x, y = map(root, atom.terms)
            if x != y:
                parent[x] = y

    labels = {}
    for term in names:
        labels.setdefault(root(term), len(labels))
    size = len(labels)
    _, arities, constants = parse_problem(axioms, hypothesis)
    if size not in DOMAIN_SIZES or not fits_table(size, arities, constants):
        return None
    search = Search([], size)

    def value(term):
        label = labels.get(root(term), 0)
        search.cells[term.type, term.name, tuple(map(value, term.args))] = label
        return label

    for term in names:
        value(term)
    for atom in facts:
        point = tuple(map(value, atom.terms))
        if atom.predicate != "=":
            search.cells["pred", atom.predicate, point] = True
    model = search.export(arities, constants)
    return model if verify_model(axioms, hypothesis, model) else None


def find_counterexample(axioms, hypothesis, *, table_attempts=None):
    try:
        formulas, arities, constants = parse_problem(axioms, hypothesis)
        parser = LogicParser()
        clauses = []
        for i, formula in enumerate(formulas):
            clauses.extend(parser.convert(formula, negate=i == len(axioms)))
            if len(clauses) > MAX_CLAUSES:
                raise SearchLimit
        pure_relations = not constants and all(name[0].isupper() for name in arities)
        functions = any(name[0].islower() for name in arities)
        limited = False
        for size in DOMAIN_SIZES:
            if not fits_table(size, arities, constants):
                # A larger table would not settle a smaller unfinished size.
                return None, "work_limit" if limited else "table_limit"
            search = Search(clauses, size)
            try:
                found = search.solve()
            except SearchLimit:
                # A larger domain can satisfy the same constraints with less
                # backtracking. Track gaps rather than claiming exhaustion.
                limited = True
                if functions:
                    tables = table_search.Tables(size)
                    try:
                        cells = tables.solve(clauses)
                        outcome = "candidate" if cells is not None else "no_candidate"
                    except table_search.Limit:
                        cells = None
                        outcome = "limit"
                    if table_attempts is not None:
                        table_attempts.append(
                            {"size": size, "nodes": tables.nodes, "outcome": outcome}
                        )
                elif pure_relations:
                    try:
                        cells = relational.Grounding(size, arities).solve(formulas)
                    except relational.Limit:
                        continue
                else:
                    continue
                if cells is None:
                    continue
                search.cells = cells
                found = True
            if found:
                model = search.export(arities, constants)
                if verify_model(axioms, hypothesis, model):
                    return model, "verified"
                return None, "unverified"
        return None, "work_limit" if limited else "bounded"
    except (SearchLimit, SizeLimit):
        return None, "work_limit"


STOP = {
    "work_limit": "The counterexample search reached its work limit.",
    "table_limit": "The model tables would exceed 128 entries.",
    "unverified": "A candidate failed verification. No counterexample is certified.",
    "bounded": f"No counterexample found with up to {DOMAIN_SIZES[-1]} objects. Larger domains remain open.",
}


def decide(
    axioms, hypothesis, strategy="hybrid", limit=MAX_ITERATIONS, *, counterexamples=True
):
    """Use model search first for identities, whose closure can be expensive."""
    engine = None if strategy == "hybrid" else InferenceEngine(strategy)
    checked = None
    table_attempts = []
    if (
        counterexamples
        and isinstance(axioms, list)
        and any(
            isinstance(s, str) and ("=" in s or "≠" in s) for s in [*axioms, hypothesis]
        )
    ):
        checked = find_counterexample(axioms, hypothesis, table_attempts=table_attempts)
        if checked[0] is not None:
            return with_model(
                {
                    "proved": False,
                    "strategy": strategy,
                    "reason": "not_run",
                    "steps": [],
                    "statistics": {
                        "iterations": 0,
                        "clauses_generated": 0,
                        "max_clause_size": 0,
                    },
                },
                axioms,
                hypothesis,
                checked,
                table_attempts,
            )
    if engine is None:

        def check_assignment(names, facts):
            nonlocal checked
            model = ground_candidate(axioms, hypothesis, names, facts)
            if model is not None:
                checked = model, "verified"

        result = HybridProver().prove(
            axioms,
            hypothesis,
            limit,
            on_candidate=check_assignment if checked is not None else None,
        )
        if checked is not None and checked[0] is not None:
            result["model_source"] = "ground_assignment"
    else:
        engine.max_iterations = limit
        engine.prove(axioms, hypothesis)
        result = engine.result()
    if not counterexamples or result["proved"]:
        return result
    return with_model(
        result,
        axioms,
        hypothesis,
        checked
        or find_counterexample(axioms, hypothesis, table_attempts=table_attempts),
        table_attempts,
    )


def with_model(result, axioms, hypothesis, checked, table_attempts):
    model, outcome = checked
    if table_attempts:
        result["table_attempts"] = table_attempts
        if model is not None and table_attempts[-1]["outcome"] == "candidate":
            result.setdefault("model_source", "table_propagation")
    result["model_search"] = outcome
    if model is None:
        note = STOP[outcome]
        result["message"] += " " + note
        result["trace"] += "\n" + note
        return result

    report = {"axioms": axioms, "hypothesis": hypothesis, "model": model}
    size = model["size"]
    lines = [
        "COUNTEREXAMPLE",
        "Domain: " + ", ".join(map(str, range(size))),
        *(f"{name} = {v}" for name, v in model["constants"].items()),
    ]
    for table in model["functions"] + model["predicates"]:
        points = product(range(size), repeat=table["arity"])
        for args, value in zip(points, table["values"]):
            suffix = "(" + ", ".join(map(str, args)) + ")" if args else ""
            lines.append(f"{table['name']}{suffix} = {value}")
    lines.extend(f"True  · {text}" for text in axioms)
    lines.append(f"False · {hypothesis}")
    lines.append("The hypothesis does not follow from these axioms.")
    return {
        **result,
        "status": "counterexample",
        "reason": "finite_model",
        "resolution_reason": result["reason"],
        "message": "The hypothesis can be false even when every axiom is true."
        if axioms
        else "The hypothesis can be false in this interpretation.",
        "counterexample": report,
        "trace": "\n".join(lines),
    }
