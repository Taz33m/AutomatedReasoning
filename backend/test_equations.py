"""Exercise the congruence selector and the exported resolution certificates."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from counterexample import decide
from ground_resolution import GroundSearch, try_ground
from verify_ground import verify_ground
from verify_model import verify_model

HERE = Path(__file__).resolve().parents[1] / "benchmarks/university/harder"
CASES = {r["id"]: r for r in json.loads((HERE / "algebra.json").read_text())}


class EquationTests(unittest.TestCase):
    def replay(self, axioms, goal):
        with patch.object(GroundSearch, "with_identity", side_effect=AssertionError):
            result = try_ground(axioms, goal, 1000, [])
        self.assertIsNotNone(result)
        steps = [step.as_dict() for step in result["steps"]]
        self.assertTrue(verify_ground(axioms, goal, steps))
        return steps

    def test_both_arguments_and_nested_context(self):
        axioms = ["A = B", "C = B", "D = E"]
        goal = "wrap(pair(g(C), D)) = wrap(pair(g(A), E))"
        steps = self.replay(axioms, goal)
        rules = {step["source"] for step in steps if step["operation"] == "identity"}
        self.assertIn("Substitution in pair, argument 1", rules)
        self.assertIn("Substitution in pair, argument 2", rules)
        self.assertIn("Transitivity", rules)
        self.assertFalse(verify_ground(axioms[:-1], goal, steps))
        binding = next(
            step["substitutions"] for step in steps if "u0" in step["substitutions"]
        )
        binding["u0"] = "E"
        self.assertFalse(verify_ground(axioms, goal, steps))

    def test_shorter_equivalent_inputs(self):
        for key in (
            "alg-modular-interval-return",
            "alg-modular-ortho-projection",
            "alg-involutory-products",
        ):
            with self.subTest(case=key):
                row = CASES[key]
                axioms = row["axioms"]
                if key == "alg-involutory-products":
                    axioms = axioms[:3] + axioms[-1:]

                def rename(s):
                    return (
                        s.replace("meet", "low")
                        .replace("join", "high")
                        .replace("mul", "op")
                    )

                changed = [rename(s) for s in reversed(axioms)]
                self.replay(changed, rename(row["hypothesis"]))

    def test_weakening_an_identity_is_detected(self):
        for key in (
            "alg-interval-return",
            "alg-ortho-projection",
            "alg-central-squares",
        ):
            row = CASES[key]
            answer = decide(row["axioms"], row["hypothesis"])
            self.assertTrue(verify_model(**answer["counterexample"]))

    def test_no_injectivity_or_independent_repeated_variables(self):
        for axioms, goal in [
            (["f(A) = f(B)"], "A = B"),
            (["forall x p(x,x) = A"], "p(B,C) = A"),
            (["A = B", "C = D or B = D"], "g(C) = g(B)"),
        ]:
            with self.subTest(goal=goal):
                self.assertIsNone(try_ground(axioms, goal, 1000, []))
                answer = decide(axioms, goal)
                self.assertTrue(verify_model(**answer["counterexample"]))

    def test_inconsistent_premises_replay_without_goal(self):
        axioms = ["A=B", "g(f(A)) != g(f(B))"]
        steps = self.replay(axioms, "P")
        self.assertFalse(any(step["operation"] == "negated_goal" for step in steps))

    def test_limits_and_failed_verification(self):
        args = ["A=B"], "f(A) = f(B)"
        with patch("equations.MAX_EQUATIONS", 0):
            # After a capped selection, the older strategy is still available.
            self.assertTrue(try_ground(*args, 1000, [])["proved"])
        attempts = []
        with patch("ground_resolution.verify_ground", return_value=False):
            self.assertIsNone(try_ground(*args, 1000, attempts))
        self.assertEqual(attempts[-1]["reason"], "unverified")
