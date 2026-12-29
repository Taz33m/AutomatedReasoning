"""Counterexample certificates are checked independently of proof and search."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from verify_model import evaluate_model, verify_model


def table(name, arity, *values):
    return {"name": name, "arity": arity, "values": list(values)}


def model(*predicates, size=2, constants=None, functions=()):
    return {
        "size": size,
        "constants": constants or {},
        "functions": list(functions),
        "predicates": list(predicates),
    }


class VerifyModelTests(unittest.TestCase):
    def test_evaluation_includes_every_formula(self):
        m = model(table("P", 0, False))
        self.assertEqual(evaluate_model(["P", "not P"], "true", m), [False, True, True])
        self.assertEqual(evaluate_model([], "P", m), [False])
        self.assertIsNone(evaluate_model(["P"], "Q", m))
        self.assertIsNone(evaluate_model(["P"], "forall x " * 30 + "true", m))

    def test_counterexample_needs_all_premises_and_a_false_conclusion(self):
        m = model(table("P", 0, False), table("Q", 0, True), size=1)
        self.assertTrue(verify_model(["P → Q", "Q"], "P", m))
        self.assertFalse(verify_model(["P", "Q"], "P", m))
        self.assertFalse(verify_model(["P → Q", "Q"], "Q", m))
        self.assertTrue(verify_model(["¬P ∧ (Q ↔ ⊤)"], "P ∨ ⊥", m))
        self.assertTrue(verify_model([], "false", model(size=1)))
        self.assertFalse(verify_model([], "true", model(size=1)))

    def test_shadowing_and_universal_closure(self):
        m = model(table("P", 1, True, False), constants={"A": 0, "B": 0})
        premises = ["P(A)", "P(B)", "exists x (P(x) and (exists x not P(x)) and P(x))"]
        self.assertTrue(verify_model(premises, "P(x)", m))
        self.assertFalse(verify_model(premises, "exists x P(x)", m))
        self.assertFalse(verify_model([*premises, "P(x)"], "false", m))

    def test_quantifier_order(self):
        m = model(table("R", 2, True, False, False, True))
        each = "∀x ∃y R(x,y)"
        shared = "∃y ∀x R(x,y)"
        self.assertTrue(verify_model([each], shared, m))
        self.assertFalse(verify_model([shared], each, m))

    def test_nested_functions_and_row_major_tables(self):
        m = model(
            table("R", 2, False, True, False, False),
            constants={"R": 0, "B": 1},
            functions=[table("f", 1, 1, 0), table("g", 2, 0, 1, 0, 0)],
        )
        self.assertTrue(verify_model(["R(R,B)", "R(f(B),g(R,B))"], "R(B,R)", m))
        self.assertFalse(verify_model(["R(R,B)"], "R(f(f(R)),f(R))", m))

    def test_invalid_certificates(self):
        p = table("P", 1, True, False)
        m = model(p, constants={"A": 0}, functions=[table("f", 1, 1, 0)])
        goal = "P(f(A))"
        self.assertTrue(verify_model([], goal, m))
        for changes in (
            [{"size": n} for n in (True, 0, 11, 2.0, None)]
            + [{"constants": c} for c in ({}, {"A": False}, {"A": 2}, {"A": 0, "B": 0})]
            + [
                {"functions": []},
                {"functions": [table("f", 1, 1, True)]},
                {"functions": [table("f", 1, 1, -1)]},
                {"functions": [table("f", 1, 1, 2)]},
                {"functions": [table("g", 1, 1, 0)]},
                {"predicates": None},
                {"predicates": [None]},
                {"predicates": [table([], 1, True, False)]},
                {"predicates": [table("P", True, True, False)]},
                {"predicates": [table("P", 1, True, 0)]},
                {"predicates": [table("P", 1, False)]},
                {"predicates": [table("P", 1, True, False, False)]},
                {"predicates": [{**p, "extra": 0}]},
                {"extra": 1},
            ]
        ):
            with self.subTest(changes=changes):
                self.assertFalse(verify_model([], goal, {**m, **changes}))

    def test_domain_bounds_even_without_tables(self):
        for size in range(1, 11):
            self.assertTrue(verify_model([], "false", model(size=size)))
        self.assertFalse(verify_model([], "false", model(size=11)))

    def test_ten_objects_still_have_a_128_entry_budget(self):
        # The last cells are the only true ones. All eight names can alias.
        m = model(
            table("R", 2, *([False] * 99), True),
            table("P", 1, *([False] * 9), True),
            table("Q", 1, *([False] * 9), True),
            size=10,
            constants=dict.fromkeys("ABCDEFGH", 9),
        )
        premises = ["R(A,B)", "P(C)", "Q(D)", "E = F", "G = H"]
        self.assertTrue(verify_model(premises, "false", m))
        m["constants"]["I"] = 9
        self.assertIsNone(evaluate_model([*premises, "A = I"], "false", m))

    def test_signature_is_exact_even_in_skipped_branches(self):
        p = table("P", 0, False)
        self.assertFalse(verify_model(["true or P"], "false", model()))
        self.assertFalse(verify_model([], "false", model(p)))
        self.assertFalse(verify_model([], "P and Q", model(p, p)))
        self.assertFalse(verify_model(["true or P(x)"], "P", model(p)))
        self.assertFalse(verify_model([], "P)", model(p)))
        self.assertFalse(verify_model([None], "false", model()))
        self.assertFalse(verify_model([], "false", {}))

    def test_entries_and_evaluation_are_bounded(self):
        p = table("P", 7, *([False] * 128))
        goal = "P(x,x,x,x,x,x,x)"
        self.assertTrue(verify_model([], goal, model(p)))
        self.assertFalse(
            verify_model([], goal.replace("x", "A"), model(p, constants={"A": 0}))
        )
        self.assertFalse(verify_model(["forall x " * 30 + "true"], "false", model()))

    def test_cli(self):
        raw = json.dumps({"axioms": [], "hypothesis": "false", "model": model()})
        for data, expected in (
            (raw, 0),
            (raw.replace("false", "true"), 1),
            (raw.replace('"size": 2', '"size": 1, "size": 2'), 1),
            ("{", 1),
        ):
            result = subprocess.run(
                [sys.executable, Path(__file__).with_name("verify_model.py")],
                check=False,
                input=data,
                text=True,
                capture_output=True,
                timeout=5,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
