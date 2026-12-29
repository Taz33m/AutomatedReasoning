"""Score a checkout through the local Flask test client. No network or server."""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
SETS = {"development": 32, "holdout": 27, "yale": 4, "challenge": 10, "final": 23}

# Theorem and counterexample IDs in the order explained in harder/transfer.md.
PAIRS = ((13, 10), (7, 16), (14, 5), (11, 15), (4, 9), (1, 6), (3, 8), (12, 2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout", type=Path, default=HERE.parents[1])
    p.add_argument(
        "--csv", action="store_true", help="Write per-case results to stdout"
    )
    suites = p.add_mutually_exclusive_group()
    suites.add_argument(
        "--harder",
        action="store_true",
        help="Score the scaling, Pelletier and held-out blocks, including open cases",
    )
    suites.add_argument(
        "--probes",
        action="store_true",
        help="Run the separate search-limit probes only",
    )
    suites.add_argument(
        "--transfer", action="store_true", help="Run the 16 matched transfer cases"
    )
    suites.add_argument(
        "--algebra", action="store_true", help="Run the 13 algebra questions"
    )
    suites.add_argument(
        "--sweep", action="store_true", help="Run the ten binary table scaling checks"
    )
    args = p.parse_args()
    groups = {"probes/bounds": 3} if args.probes else SETS
    if args.harder:
        groups = {"harder/scaling": 24, "harder/pelletier": 30, "harder/held": 16}
    if args.transfer:
        groups = {"harder/transfer": 16}
    if args.algebra:
        groups = {"harder/algebra": 13}
    if args.sweep:
        groups = {"harder/sweep": 10}
    sys.path.insert(0, str(args.checkout.resolve() / "backend"))
    from api import app
    from verify_model import verify_model

    client = app.test_client()
    rows, seen = [], set()
    for group, count in groups.items():
        problems = json.loads((HERE / f"{group}.json").read_text())
        if len(problems) != count:
            raise ValueError(f"{group} should have {count} cases")
        for case in problems:
            key = case["id"]
            if key in seen:
                raise ValueError(f"Duplicate case {key}")
            seen.add(key)
            data = {k: case[k] for k in ("axioms", "hypothesis")}
            start = perf_counter()
            response = client.post("/api/prove", json={**data, "counterexamples": True})
            ms = round((perf_counter() - start) * 1000, 3)
            result = response.get_json(silent=True) or {}
            status = result.get("status", "error")
            size = None
            if status == "counterexample":
                report = result["counterexample"]
                size = report["model"]["size"]
                if not verify_model(**data, model=report["model"]) or any(
                    report[k] != v for k, v in data.items()
                ):
                    status = "bad_certificate"
            if status == "proved" and (
                not result["steps"] or result["steps"][-1]["clause"] != "□"
            ):
                status = "bad_proof"
            matches = response.status_code == 200 and status == case["expected"]
            if "minimum" in case:
                matches = matches and size == case["minimum"]
            if status == "proved" and result.get("strategy") == "ground_resolution":
                from verify_ground import verify_ground

                if not verify_ground(**data, steps=result["steps"]):
                    status = "bad_proof"
                    matches = False
            rows.append(
                {
                    "group": group,
                    "id": key,
                    "expected": case["expected"],
                    "actual": status,
                    "strategy": result.get("strategy"),
                    "proof_steps": len(result["steps"]) if status == "proved" else None,
                    "reason": result.get("reason", result.get("error", "")),
                    "clauses": result.get("statistics", {}).get("clauses_generated"),
                    "model_search": result.get("model_search"),
                    "model_source": result.get("model_source"),
                    "size": size,
                    "ms": ms,
                    "match": matches,
                }
            )
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    else:
        for row in rows:
            if not row["match"]:
                print(row["id"], row["actual"], row["reason"])
        for group in [*groups, "total"]:
            selected = [r for r in rows if group == "total" or r["group"] == group]
            matches = sum(r["match"] for r in selected)
            print(
                group,
                f"{matches}/{len(selected)}",
                dict(Counter(r["actual"] for r in selected)),
            )
        if args.transfer:
            scored = {row["id"]: row["match"] for row in rows}
            complete = sum(
                all(scored[f"transfer-{key:02d}"] for key in pair) for pair in PAIRS
            )
            print(f"Complete pairs {complete}/{len(PAIRS)}")
    return int(not all(r["match"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())
