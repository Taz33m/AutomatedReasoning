"""Find a proof or a small counterexample using only the Python standard library."""

import argparse
import json
import sys

from counterexample import check_result
from inference_engine import HybridProver
from logic_parser import FormulaError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--axiom", action="append", default=[], help="Repeat for each premise."
    )
    parser.add_argument("--goal", required=True, help="Formula to test.")
    parser.add_argument(
        "--certificate",
        action="store_true",
        help="Write only a verified counterexample as JSON. Exit 1 if none was found.",
    )
    args = parser.parse_args()
    try:
        resolution = HybridProver().prove(args.axiom, args.goal)
        result = check_result(resolution, args.axiom, args.goal)
    except FormulaError as error:
        parser.error(f"{error.field or 'problem'}: {error}")

    if args.certificate:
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
