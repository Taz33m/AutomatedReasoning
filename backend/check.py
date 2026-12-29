"""Find a proof or a small counterexample using only the Python standard library."""

import argparse
import json
import sys

from counterexample import decide
from logic_parser import FormulaError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--axiom", action="append", default=[], help="Repeat for each premise."
    )
    parser.add_argument("--goal", required=True, help="Formula to test.")
    output = parser.add_mutually_exclusive_group()
    output.add_argument(
        "--ground-proof",
        action="store_true",
        help="Write a replayable ground proof as JSON. Exit 1 for other results.",
    )
    output.add_argument(
        "--certificate",
        action="store_true",
        help="Write only a verified counterexample as JSON. Exit 1 if none was found.",
    )
    args = parser.parse_args()
    try:
        result = decide(args.axiom, args.goal)
    except FormulaError as error:
        parser.error(f"{error.field or 'problem'}: {error}")

    if args.ground_proof:
        if "ground_proof" not in result:
            print("No ground certificate for this result.", file=sys.stderr)
            return 1
        print(
            json.dumps(
                {
                    **result["ground_proof"],
                    "steps": [s.as_dict() for s in result["steps"]],
                }
            )
        )
    elif args.certificate:
        if "counterexample" not in result:
            print(result["message"], file=sys.stderr)
            return 1
        print(json.dumps(result["counterexample"], indent=2))
    else:
        print(result["trace"])
        if result["status"] == "unknown":
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
