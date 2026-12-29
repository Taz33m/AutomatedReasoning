"""Generate two finite table problems at each size and check their witnesses."""

import json
import subprocess
import sys
from itertools import combinations, pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = "ABCDEFGH"


def fixtures(names):
    """Allocate the home-away fixtures of two colleges to shared time slots."""
    axioms = [
        " and ".join(f"{x} != {y}" for x, y in combinations(names, 2)),
        "forall x slot(A,x) = x",
        "forall x forall y slot(x,y) = slot(y,x)",
        "forall x forall y forall z (slot(x,y) = slot(x,z) implies y = z)",
        "slot(B,C) = D",
    ]
    return axioms, "slot(B,B) = A", "slot", lambda i, j: (i + j) % len(names)


def buffer(names):
    """Combine batches in a bounded queue with overflow discarded."""
    axioms = [
        "forall x merge(A,x) = x",
        "forall x merge(x,A) = x",
        "forall x forall y forall z merge(merge(x,y),z) = merge(x,merge(y,z))",
        *(f"merge({x},B) = {y}" for x, y in pairwise(names[1:])),
        f"merge({names[-1]},B) = {names[-1]}",
    ]
    goal = f"merge({names[-2]},B) = {names[-2]}"
    return axioms, goal, "merge", lambda i, j: min(i + j, len(names) - 1)


def generate():
    for n in range(4, 9):
        for family in (fixtures, buffer):
            names = LABELS[:n]
            axioms, goal, symbol, op = family(names)
            case = {
                "id": f"sweep-{family.__name__}-{n}",
                "axioms": axioms,
                "hypothesis": goal,
                "expected": "counterexample",
                "minimum": n,
            }
            values = [op(i, j) for i in range(n) for j in range(n)]
            model = {
                "size": n,
                "constants": {c: i for i, c in enumerate(names)},
                "functions": [{"name": symbol, "arity": 2, "values": values}],
                "predicates": [],
            }
            yield case, {"axioms": axioms, "hypothesis": goal, "model": model}


if __name__ == "__main__":
    verifier = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else HERE.parents[2] / "backend/verify_model.py"
    )
    cases = []
    for case, certificate in generate():
        print(case["id"], flush=True)
        subprocess.run(
            [sys.executable, "-B", str(verifier)],
            check=True,
            input=json.dumps(certificate),
            text=True,
        )
        cases.append(case)
    if json.loads((HERE / "sweep.json").read_text()) != cases:
        raise SystemExit("The published questions differ from the generator.")
