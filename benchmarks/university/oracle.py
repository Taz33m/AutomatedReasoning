"""Independent classical FOL audit. Run with z3-solver and one or more JSON arrays."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import z3

TOKEN = re.compile(r"[a-zA-Z][a-zA-Z0-9_]*|!=|\S")
NORMAL = dict(
    zip("∀∃¬∧∨→↔≠", ["forall", "exists", "not", "and", "or", "implies", "iff", "!="])
)
PRECEDENCE = {"iff": 1, "implies": 2, "or": 3, "and": 4}
RESERVED = set(NORMAL.values()) | {"true", "false"}
VARIABLE = re.compile(r"[a-z][a-zA-Z0-9_]*")
OBJECT = z3.DeclareSort("Object")  # Nonempty, no upper bound or distinct-name axiom.


class Problem:
    def __init__(self):
        self.symbols = {}

    def apply(self, name, args, predicate):
        key = ("pred:" if predicate else "func:") + name
        if key not in self.symbols:
            result = z3.BoolSort() if predicate else OBJECT
            self.symbols[key] = z3.Function(key, *([OBJECT] * len(args)), result)
        func = self.symbols[key]
        if func.arity() != len(args):
            raise ValueError(f"inconsistent arity of {name}")
        return func(*args)

    def parse(self, source):
        self.tokens = [NORMAL.get(t, t) for t in TOKEN.findall(source)] + [None]
        self.i = 0
        self.free = {}
        expr = self.formula({})
        if self.peek is not None:
            raise ValueError(f"unexpected token {self.peek!r}")
        return z3.ForAll(list(self.free.values()), expr) if self.free else expr

    @property
    def peek(self):
        return self.tokens[self.i]

    def take(self, expected=None):
        token = self.peek
        if token is None or (expected is not None and token != expected):
            raise ValueError(f"expected {expected or 'expression'}, got {token!r}")
        self.i += 1
        return token

    def arguments(self, env):
        self.take("(")
        args = [self.term(env)]
        while self.peek == ",":
            self.take()
            args.append(self.term(env))
        self.take(")")
        return args

    def term(self, env):
        name = self.take()
        if name[0].isupper():
            return z3.Const("const:" + name, OBJECT)
        if name in RESERVED or not VARIABLE.fullmatch(name):
            raise ValueError(f"expected a term, got {name!r}")
        if self.peek == "(":
            return self.apply(name, self.arguments(env), False)
        if name in env:
            return env[name]
        return self.free.setdefault(name, z3.Const("free:" + name, OBJECT))

    def prefix(self, env):
        t = self.peek
        if t in ("forall", "exists"):
            self.take()
            name = self.take()
            if name in RESERVED or not VARIABLE.fullmatch(name):
                raise ValueError(f"invalid bound variable {name!r}")
            var = z3.FreshConst(OBJECT)
            quantifier = z3.ForAll if t == "forall" else z3.Exists
            return quantifier([var], self.formula({**env, name: var}))
        if t == "not":
            self.take()
            return z3.Not(self.prefix(env))
        if t == "(":
            self.take()
            body = self.formula(env)
            self.take(")")
            return body
        if t in ("true", "false"):
            return z3.BoolVal(self.take() == "true")
        if t and t[0].isupper() and self.tokens[self.i + 1] not in ("=", "!="):
            name = self.take()
            args = self.arguments(env) if self.peek == "(" else []
            return self.apply(name, args, True)
        left = self.term(env)
        op = self.take()
        if op not in ("=", "!="):
            raise ValueError(f"expected equality or disequality, got {op!r}")
        right = self.term(env)
        return left == right if op == "=" else left != right

    def formula(self, env, minimum=1):
        left = self.prefix(env)
        while (power := PRECEDENCE.get(self.peek, 0)) >= minimum:
            op = self.take()
            right = self.formula(env, power if op == "implies" else power + 1)
            if op == "iff":
                left = left == right
            elif op == "implies":
                left = z3.Implies(left, right)
            elif op == "or":
                left = z3.Or(left, right)
            else:
                left = z3.And(left, right)
        return left


def check(axioms, hypothesis, timeout_ms):
    problem = Problem()
    solver = z3.Solver()
    solver.set(timeout=timeout_ms)
    for axiom in axioms:
        solver.add(problem.parse(axiom))
    # Close free variables inside the negation, just as for each premise.
    solver.add(z3.Not(problem.parse(hypothesis)))
    result = solver.check()
    if result == z3.unknown:
        return {"actual": "unknown", "reason": solver.reason_unknown()}
    return {"actual": "proved" if result == z3.unsat else "counterexample"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--timeout-ms", type=int, default=5000, help="per solver check")
    args = parser.parse_args()
    if args.timeout_ms < 1:
        parser.error("--timeout-ms must be positive")
    counts = Counter()
    results = []
    for path in args.files:
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            parser.error(f"{path}: {exc}")
        if not isinstance(rows, list) or not rows:
            parser.error(f"{path} must contain a nonempty JSON array")
        for index, row in enumerate(rows):
            record = {"file": str(path), "index": index}
            try:
                record.update(id=row["id"], expected=row["expected"])
                if row["expected"] not in ("proved", "counterexample"):
                    raise ValueError("invalid expected outcome")
                if not isinstance(row["axioms"], list):
                    raise TypeError("axioms must be a list")
                record.update(check(row["axioms"], row["hypothesis"], args.timeout_ms))
                if record["actual"] == "unknown":
                    status = "unknown"
                else:
                    status = (
                        "match" if record["actual"] == row["expected"] else "mismatch"
                    )
            except (
                ValueError,
                TypeError,
                KeyError,
                RecursionError,
                z3.Z3Exception,
            ) as exc:
                record.update(reason=str(exc))
                status = "error"
            counts[status] += 1
            results.append({**record, "status": status})
    print(
        json.dumps(
            {
                "z3": z3.get_version_string(),
                "timeout_ms": args.timeout_ms,
                "counts": counts,
                "results": results,
            },
            indent=2,
        )
    )
    if counts["error"]:
        return 2
    return int(bool(counts["unknown"] or counts["mismatch"]))


if __name__ == "__main__":
    raise SystemExit(main())
