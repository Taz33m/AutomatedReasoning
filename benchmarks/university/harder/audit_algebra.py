"""Replay finite witnesses, check nonvacuity and prove controls using the external oracle."""

import hashlib
import json
import sys
from itertools import product
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(REPO / "backend"), str(REPO / "benchmarks/university")]
import oracle

from verify_model import evaluate_model

DIGEST = "ec7d158ef3b53288c31ae81a935c3b14f6df4019b3a8c6030ade576ed508aa49"


def model(elements, constants=None, **ops):
    domain = list(elements)
    tables = []
    for name, fn in ops.items():
        arity = fn.__code__.co_argcount
        values = [domain.index(fn(*args)) for args in product(domain, repeat=arity)]
        tables.append({"name": name, "arity": arity, "values": values})
    binding = {k: domain.index(v) for k, v in (constants or {}).items()}
    return {
        "size": len(domain),
        "constants": binding,
        "functions": tables,
        "predicates": [],
    }


def lattice(n, links, dual=False):
    # Interior comparisons are specified explicitly. Zero and n-1 are bounds.
    def below(x, y):
        return x == y or x == 0 or y == n - 1 or (x, y) in links

    def meet(x, y):
        return x if below(x, y) else y if below(y, x) else 0

    def join(x, y):
        return y if below(x, y) else x if below(y, x) else n - 1

    if dual:
        return model(
            range(n),
            {"Bottom": 0, "Top": n - 1},
            join=join,
            meet=meet,
            dual=lambda x: n - 1 - x,
        )
    return model(range(n), join=join, meet=meet)


def heyting():
    sets = [0, 1, 2, 3, 7]

    def res(y, z):
        return max(x for x in sets if (x & y & z) == (x & y))

    return model(
        sets,
        {"Bottom": 0, "Top": 7},
        join=lambda x, y: x | y,
        meet=lambda x, y: x & y,
        res=res,
    )


def matrices():
    # Entries use the order (upper left, upper right, lower left, lower right).
    def compose(x, y):
        a, b, c, d = x
        e, f, g, h = y
        return (a * e ^ b * g, a * f ^ b * h, c * e ^ d * g, c * f ^ d * h)

    def plus(x, y):
        return tuple(a ^ b for a, b in zip(x, y))

    def rev(x):
        a, b, c, d = x
        return a, c, b, d

    all_mats = list(product(range(2), repeat=4))
    unit = (1, 0, 0, 1)
    ring = model([x for x in all_mats if not x[2]], plus=plus, mul=compose)
    monoid = model(
        [x for x in all_mats if sum(x) <= 1 or x == unit],
        {"Id": unit},
        compose=compose,
        rev=rev,
    )
    return ring, monoid


def witnesses():
    ring, monoid = matrices()
    diamond = lattice(6, set(), True)
    return {
        "interval-return": lattice(5, {(1, 2)}),
        "modular-interval-return": lattice(5, set()),
        "ortho-projection": lattice(6, {(1, 2), (3, 4)}, True),
        "modular-ortho-projection": diamond,
        "modular-ortho-distribution": diamond,
        "heyting-prelinearity": heyting(),
        "steiner-translation": model(
            range(1, 8), line=lambda x, y: x if x == y else x ^ y
        ),
        "medial-steiner-translation": model(range(3), line=lambda x, y: (-x - y) % 3),
        "latin-reflections": model(range(5), act=lambda x, y: (2 * y - x) % 5),
        "central-squares": model(
            range(8),
            {"Unit": 0},
            mul=lambda x, y: ((x ^ y) & 4) + (x + (-y if x & 4 else y)) % 4,
        ),
        "involutory-products": model(range(4), {"Unit": 0}, mul=lambda x, y: x ^ y),
        "triangular-ring": ring,
        "inverse-monoid-projections": monoid,
    }


def main():
    if not __debug__:
        raise SystemExit("Run without -O so all validation assertions are active.")
    data = (HERE / "algebra.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST
    models = witnesses()
    for row in json.loads(data):
        key, axioms, goal = row["id"], row["axioms"], row["hypothesis"]
        assert key.startswith("alg-") and len(axioms) <= 24
        for f in [*axioms, goal]:
            p = oracle.Problem()
            p.parse(f)
            assert not p.free and len(oracle.TOKEN.findall(f)) <= 256
        witness = models.pop(key[4:])
        values = evaluate_model(axioms, goal, witness)
        positive = row["expected"] == "proved"
        assert values == [True] * len(axioms) + [positive], (key, values)
        if positive:
            result = oracle.check(axioms, goal, 5000)
            assert result["actual"] == "proved", (key, result)
        else:
            assert row["expected"] == "counterexample"
        print(
            key,
            witness["size"],
            "proved by Z3" if positive else "verified counterexample",
        )
    assert not models


if __name__ == "__main__":
    main()
