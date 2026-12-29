"""Check a finite counterexample directly against the original formulas.

Run python backend/verify_model.py with {axioms, hypothesis, model} on stdin.
The verifier uses neither clause conversion nor the search engines.
"""

import json
import sys

from logic_parser import Grammar, SizeLimit

# Ten objects still fit a binary relation and a name per object in 128 entries.
DOMAIN_SIZES = range(1, 11)
MAX_ENTRIES = 128
MAX_STEPS = 100_000


def _signature(formulas):
    """Collect symbols even in branches that evaluation might short-circuit."""
    constants, functions, predicates = set(), {}, {}

    def record(symbols, name, args):
        if name != "=" and symbols.setdefault(name, len(args)) != len(args):
            raise ValueError("Inconsistent arity")
        for term in args:
            if term.type == "const":
                constants.add(term.name)
            elif term.type == "func":
                record(functions, term.name, term.args)

    def visit(node):
        if node[0] == "atom":
            record(predicates, node[1].predicate, node[1].terms)
        else:
            for child in node[1:]:
                if isinstance(child, tuple):
                    visit(child)

    for formula in formulas:
        visit(formula)
    return constants, functions, predicates


def _tables(rows, expected, size, valid):
    if type(rows) is not list or len(rows) != len(expected):
        raise ValueError("Wrong number of tables")
    tables = {}
    for row in rows:
        if type(row) is not dict or row.keys() != {"name", "arity", "values"}:
            raise ValueError("Invalid table")
        name, arity, values = row["name"], row["arity"], row["values"]
        if (
            type(name) is not str
            or name in tables
            or type(arity) is not int
            or expected.get(name) != arity
            or type(values) is not list
            or len(values) != size**arity
            or not all(map(valid, values))
        ):
            raise ValueError("Invalid interpretation")
        tables[name] = values
    return tables


class _Evaluator:
    def __init__(self, formulas, model):
        if type(model) is not dict or model.keys() != {
            "size",
            "constants",
            "functions",
            "predicates",
        }:
            raise ValueError("Invalid model")
        self.size = model["size"]
        if type(self.size) is not int or self.size not in DOMAIN_SIZES:
            raise ValueError("Invalid domain")

        names, functions, predicates = _signature(formulas)
        entries = len(names) + sum(
            self.size**arity
            for symbols in (functions, predicates)
            for arity in symbols.values()
        )
        if entries > MAX_ENTRIES:
            raise SizeLimit

        def object_id(value):
            return type(value) is int and 0 <= value < self.size

        self.constants = model["constants"]
        if (
            type(self.constants) is not dict
            or self.constants.keys() != names
            or not all(map(object_id, self.constants.values()))
        ):
            raise ValueError("Invalid constants")
        self.functions = _tables(model["functions"], functions, self.size, object_id)
        self.predicates = _tables(
            model["predicates"], predicates, self.size, lambda x: type(x) is bool
        )
        self.remaining = MAX_STEPS

    def _step(self):
        self.remaining -= 1
        if self.remaining < 0:
            raise SizeLimit

    def _value(self, term, env):
        self._step()
        if term.type == "var":
            return env[term.name]
        if term.type == "const":
            return self.constants[term.name]
        return self.functions[term.name][self._index(term.args, env)]

    def _index(self, terms, env):
        # Row-major order. The rightmost argument varies fastest.
        index = 0
        for term in terms:
            index = index * self.size + self._value(term, env)
        return index

    def holds(self, node, env):
        self._step()
        op = node[0]
        if op == "atom":
            atom = node[1]
            if atom.predicate == "=":
                left, right = atom.terms
                return self._value(left, env) == self._value(right, env)
            return self.predicates[atom.predicate][self._index(atom.terms, env)]
        if op in ("true", "false"):
            return op == "true"
        if op in ("forall", "exists"):
            quantify = all if op == "forall" else any
            return quantify(
                self.holds(node[2], {**env, node[1]: i}) for i in range(self.size)
            )
        left = self.holds(node[1], env)
        if op == "not":
            return not left
        if op == "and":
            return left and self.holds(node[2], env)
        if op == "or":
            return left or self.holds(node[2], env)
        if op == "implies":
            return not left or self.holds(node[2], env)
        if op == "iff":
            return left == self.holds(node[2], env)
        raise ValueError("Unknown operator")


def evaluate_model(
    axioms: list[str], hypothesis: str, model: dict
) -> list[bool] | None:
    """Evaluate all formulas, hypothesis last. Invalid or over-budget inputs yield None."""
    if type(axioms) is not list or len(axioms) > 24:
        return None
    try:
        formulas = [Grammar(text).parse() for text in [*axioms, hypothesis]]
        check = _Evaluator(formulas, model)
        return [check.holds(formula, {}) for formula in formulas]
    except (ValueError, SizeLimit, RecursionError):
        return None


def verify_model(axioms: list[str], hypothesis: str, model: dict) -> bool:
    """Accept only a complete model satisfying every axiom and falsifying the goal."""
    values = evaluate_model(axioms, hypothesis, model)
    return values is not None and all(values[:-1]) and not values[-1]


def _unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def main():
    try:
        raw = sys.stdin.buffer.read(512 * 1024 + 1)
        if len(raw) > 512 * 1024:
            raise SizeLimit
        data = json.loads(raw, object_pairs_hook=_unique_keys)
        if (
            type(data) is dict
            and data.keys() == {"axioms", "hypothesis", "model"}
            and verify_model(**data)
        ):
            print("Verified counterexample.")
            return 0
    except (ValueError, SizeLimit, RecursionError):
        pass
    print("Counterexample did not verify.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
