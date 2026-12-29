"""Find small countermodels. Search clauses, then check the original formulas."""

from itertools import product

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
        self.work = MAX_WORK
        self.cells = {}

    def read(self, kind, name, args, env):
        self.work -= 1
        if self.work < 0:
            raise SearchLimit
        if kind == "var":
            return env[name]
        point = tuple(self.read(a.type, a.name, a.args, env) for a in args)
        if name == "=":
            return point[0] == point[1]
        return self.cells[kind, name, point]

    def satisfies(self):
        for clause, variables in self.clauses:
            for values in product(self.domain, repeat=len(variables)):
                env = dict(zip(variables, values))
                if not any(
                    self.read("pred", lit.predicate, lit.terms, env) != lit.negated
                    for lit in clause.literals
                ):
                    return False
        return True

    def solve(self):
        try:
            return self.satisfies()
        except KeyError as missing:
            # First unassigned table entry, including private Skolem witnesses.
            (key,) = missing.args
        if len(self.cells) >= 256:
            raise SearchLimit
        for value in (False, True) if key[0] == "pred" else self.domain:
            self.cells[key] = value
            if self.solve():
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


def find_counterexample(axioms, hypothesis):
    try:
        formulas, arities, constants = parse_problem(axioms, hypothesis)
        parser = LogicParser()
        clauses = []
        for i, formula in enumerate(formulas):
            clauses.extend(parser.convert(formula, negate=i == len(axioms)))
            if len(clauses) > MAX_CLAUSES:
                raise SearchLimit
        for size in DOMAIN_SIZES:
            if len(constants) + sum(size**n for n in arities.values()) > MAX_ENTRIES:
                return None, "table_limit"
            search = Search(clauses, size)
            if search.solve():
                model = search.export(arities, constants)
                if verify_model(axioms, hypothesis, model):
                    return model, "verified"
                return None, "unverified"
        return None, "bounded"
    except (SearchLimit, SizeLimit):
        return None, "work_limit"


STOP = {
    "work_limit": "The counterexample search reached its work limit.",
    "table_limit": "The model tables would exceed 128 entries.",
    "unverified": "A candidate failed verification. No counterexample is certified.",
    "bounded": "No counterexample found with up to three objects. Larger domains remain open.",
}


def decide(
    axioms, hypothesis, strategy="hybrid", limit=MAX_ITERATIONS, *, counterexamples=True
):
    """Use model search first for identities, whose closure can be expensive."""
    engine = None if strategy == "hybrid" else InferenceEngine(strategy)
    checked = None
    if (
        counterexamples
        and isinstance(axioms, list)
        and any(
            isinstance(s, str) and ("=" in s or "≠" in s) for s in [*axioms, hypothesis]
        )
    ):
        checked = find_counterexample(axioms, hypothesis)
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
            )
    if engine is None:
        result = HybridProver().prove(axioms, hypothesis, limit)
    else:
        engine.max_iterations = limit
        engine.prove(axioms, hypothesis)
        result = engine.result()
    if not counterexamples or result["proved"]:
        return result
    return with_model(
        result, axioms, hypothesis, checked or find_counterexample(axioms, hypothesis)
    )


def with_model(result, axioms, hypothesis, checked):
    model, outcome = checked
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
