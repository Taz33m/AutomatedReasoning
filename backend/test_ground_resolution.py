"""Check the search against complete finite counts and its proof checker."""

import json
import subprocess
import sys
import unittest
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

from counterexample import decide, ground_candidate
from ground_resolution import try_ground
from logic_parser import Literal, Term
from verify_ground import verify_ground
from verify_model import verify_model

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    row["id"]: (row["axioms"], row["hypothesis"])
    for block in ("held", "transfer")
    for row in json.loads(
        (ROOT / f"benchmarks/university/harder/{block}.json").read_text()
    )
}


def avoiding_graphs(size):
    """One bit per unordered pair. Each mask contains the three edges on a triple."""
    guests = range(size)
    edges = {p: 1 << i for i, p in enumerate(combinations(guests, 2))}
    masks = [
        sum(edges[p] for p in combinations(triple, 2))
        for triple in combinations(guests, 3)
    ]
    return sum(
        all((graph & mask) not in (0, mask) for mask in masks)
        for graph in range(1 << len(edges))
    )


class GroundTests(unittest.TestCase):
    def test_dinner_boundary(self):
        self.assertEqual(avoiding_graphs(5), 12)
        self.assertEqual(avoiding_graphs(6), 0)
        five, goal = CASES["party-5"]
        six, same_goal = CASES["party-6"]
        self.assertEqual(same_goal, goal)
        self.assertTrue(verify_model(**decide(five, goal)["counterexample"]))
        args = [sys.executable, "-S", str(ROOT / "backend/check.py"), "--ground-proof"]
        for premise in six:
            args.extend(["--axiom", premise])
        result = subprocess.check_output([*args, "--goal", goal])
        certificate = json.loads(result)
        self.assertEqual(certificate["axioms"], six)
        self.assertEqual(certificate["hypothesis"], goal)
        self.assertTrue(verify_ground(**certificate))
        self.assertFalse(verify_ground(five, goal, certificate["steps"]))

    def test_dinner_across_domain_bounds(self):
        # Even a premise requiring ten distinct objects can have a proof.
        axioms, goal = CASES["party-6"]
        for size in range(3, 11):
            with self.subTest(minimum=size):
                names = "abcdefghij"[:size]
                quantifiers = "".join(f"exists {x} " for x in names)
                distinct = " and ".join(
                    f"{x} != {y}" for x, y in combinations(names, 2)
                )
                premises = [*axioms[:2], f"{quantifiers}({distinct})"]
                result = decide(premises, goal)
                if size < 6:
                    self.assertTrue(verify_model(**result["counterexample"]))
                else:
                    self.assertEqual(result["status"], "proved")
                    self.assertTrue(
                        verify_ground(
                            premises, goal, [s.as_dict() for s in result["steps"]]
                        )
                    )

    def test_limits_and_failed_replay_do_not_decide(self):
        args = CASES["party-6"]
        attempts = []
        self.assertIsNone(try_ground(*args, 1, attempts))
        self.assertEqual(attempts[-1]["reason"], "iteration_limit")
        with patch("ground_resolution.MAX_INSTANCES", 3):
            self.assertIsNone(try_ground(*args, 1000, attempts))
            self.assertEqual(attempts[-1]["reason"], "size_limit")
        with patch("ground_resolution.verify_ground", return_value=False):
            result = decide(*args, counterexamples=False)
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["attempts"][-1]["reason"], "unverified")
            self.assertNotIn("ground_proof", result)

    def test_no_unique_names_or_domain_closure(self):
        for premises, goal in [
            ([], "A != B"),
            (["exists x P(x)"], "P(A) or P(B)"),
            (["A = B", "P(A)"], "not P(B)"),
        ]:
            with self.subTest(goal=goal):
                self.assertIsNone(try_ground(premises, goal, 1000, []))
        inconsistent = try_ground(["P(A)", "not P(A)"], "Q", 1000, [])
        self.assertEqual(inconsistent["reason"], "inconsistent_axioms")

    def test_candidates_must_satisfy_the_original_formulas(self):
        a, b = Term("const", "A"), Term("const", "B")
        eq = Literal("=", (a, b))
        model = ground_candidate(["A = B"], "P(A)", [a, b], [eq])
        self.assertEqual(model["size"], 1)
        self.assertIsNone(ground_candidate(["A != B"], "P(A)", [a, b], [eq]))
        self.assertIsNone(ground_candidate([], "forall x x = x", [a], []))
        with patch("counterexample.Search.export") as export:
            self.assertIsNone(ground_candidate([], "P(A,A,A,A,A,A,A,A)", [a, b], []))
            export.assert_not_called()

    def test_recovery_requires_model_search_and_rechecking(self):
        args = CASES["transfer-09"]
        model = decide(*args)
        self.assertEqual(model["model_source"], "ground_assignment")
        self.assertTrue(verify_model(**model["counterexample"]))
        with patch("counterexample.verify_model", return_value=False):
            unknown = decide(*args)
            self.assertEqual(unknown["status"], "unknown")
            self.assertNotIn("counterexample", unknown)
        with patch("counterexample.ground_candidate") as build:
            self.assertEqual(decide(*args, counterexamples=False)["status"], "unknown")
            build.assert_not_called()
