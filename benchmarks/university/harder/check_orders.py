"""Rerun counterexample cases under reversal and five deterministic shuffles."""

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "backend"))
from counterexample import decide
from verify_model import verify_model


def orders(axioms):
    yield list(reversed(axioms))
    for seed in range(1, 6):
        order = axioms.copy()
        random.Random(seed).shuffle(order)
        yield order


def main():
    total = hits = 0
    for group in ("held", "algebra", "sweep"):
        for row in json.loads((HERE / f"{group}.json").read_text()):
            if group == "held" and row["id"] != "lattice-distribution":
                continue
            if row["expected"] != "counterexample":
                continue
            goal = row["hypothesis"]
            for index, premises in enumerate(orders(row["axioms"])):
                total += 1
                result = decide(premises, goal)
                if result["status"] != "counterexample":
                    print(row["id"], index, result["status"])
                    continue
                model = result["counterexample"]["model"]
                if not verify_model(premises, goal, model):
                    raise ValueError(f"Invalid model for {row['id']}, order {index}")
                if "minimum" in row and model["size"] != row["minimum"]:
                    raise ValueError(f"Unexpected size for {row['id']}, order {index}")
                hits += 1
    print(f"Verified under reordered premises: {hits}/{total}")
    return int(hits != total or total != 120)


if __name__ == "__main__":
    sys.exit(main())
