"""End-to-end evidence for small countermodels and honest inconclusive results."""

import json
import subprocess
import sys
import unittest
from itertools import combinations, pairwise, product
from pathlib import Path
from unittest.mock import patch

from api import app
from test_countermodels import interpretations, world
from verify_model import verify_model

EACH = "forall x exists y Trusts(x,y)"
SHARED = "exists y forall x Trusts(x,y)"


class CounterexampleTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def check(self, axioms, hypothesis, **extra):
        body = {"axioms": axioms, "hypothesis": hypothesis, "counterexamples": True}
        response = self.client.post("/api/prove", json={**body, **extra})
        self.assertEqual(response.status_code, 200)
        return response.json

    def test_quantifier_swap(self):
        result = self.check([EACH], SHARED)
        self.assertEqual(result["status"], "counterexample")
        self.assertFalse(result["proved"])
        report = result["counterexample"]
        self.assertEqual(report["model"]["size"], 2)
        self.assertTrue(verify_model(**report))
        self.assertNotIn("$s", result["trace"])
        self.assertNotIn("UNKNOWN", result["trace"])
        self.assertEqual(self.check([SHARED], EACH)["status"], "proved")
        self.assertEqual(
            self.check([EACH], SHARED, counterexamples=False)["status"], "unknown"
        )
        self.assertEqual(
            self.check(["P", "not P"], "Q")["reason"], "inconsistent_axioms"
        )

    def test_cli_with_site_packages_disabled(self):
        def run(premise, goal, *options):
            return subprocess.run(
                [
                    sys.executable,
                    "-S",
                    Path(__file__).with_name("check.py"),
                    "--axiom",
                    premise,
                    "--goal",
                    goal,
                    *options,
                ],
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )

        report = run(EACH, SHARED, "--certificate")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertTrue(verify_model(**json.loads(report.stdout)))
        self.assertIn("PROVED", run(SHARED, EACH).stdout)
        rejected = run(SHARED, EACH, "--certificate")
        self.assertEqual((rejected.returncode, rejected.stdout), (1, ""))
        self.assertEqual(run("P(", "Q").returncode, 2)

    def test_equalities_are_not_assignable_predicates(self):
        for axioms, goal in [
            ([], "A = B"),
            ([], "A ≠ B"),
            (["f(A) = f(B)"], "A = B"),
            (["A = B"], "P(A) iff not P(B)"),
            (["A = A"], "forall x x = A"),
            (["A = B", "B != C"], "A = C"),
        ]:
            with self.subTest(axioms=axioms, goal=goal):
                result = self.check(axioms, goal)
                self.assertEqual(result["resolution_reason"], "not_run")
                report = result["counterexample"]
                self.assertTrue(verify_model(**report))
                model = report["model"]
                self.assertNotIn("=", [t["name"] for t in model["predicates"]])
                model["predicates"].append(
                    {"name": "=", "arity": 2, "values": [True] * model["size"] ** 2}
                )
                self.assertFalse(verify_model(**report))

        report = self.check(["A != B", "B != C", "A != C"], "false")["counterexample"]
        self.assertEqual(report["model"]["size"], 3)
        report["model"]["constants"]["A"] = report["model"]["constants"]["B"]
        self.assertFalse(verify_model(**report))

    def test_edit(self):
        report = self.check([EACH], SHARED)["counterexample"]
        table = report["model"]["predicates"][0]
        for bits, truth in [
            ([True, False, False, True], ([True], False)),
            ([True, True, False, True], ([True], True)),
            ([False, False, False, True], ([False], False)),
        ]:
            table["values"] = bits
            r = self.client.post("/api/evaluate", json=report)
            self.assertEqual((r.json["axioms"], r.json["hypothesis"]), truth)
        table["values"].pop()
        self.assertEqual(
            self.client.post("/api/evaluate", json=report).status_code, 400
        )
        self.assertEqual(
            self.client.post("/api/prove", json={"counterexamples": "no"}).status_code,
            400,
        )

    def test_bounds_do_not_decide_a_question(self):
        # Every truth pair can have a different representative.
        needs_three = ["P(A)", "not P(B)", "not P(C)", "Q(B)", "not Q(C)"]
        result = self.check(needs_three, "false")
        self.assertEqual(result["counterexample"]["model"]["size"], 3)
        needs_four = [*needs_three, "Q(A)", "P(D)", "not Q(D)"]
        result = self.check(needs_four, "false")
        self.assertEqual(result["counterexample"]["model"]["size"], 4)
        self.assertTrue(verify_model(**result["counterexample"]))
        needs_eleven = [
            " and ".join(f"{a} != {b}" for a, b in combinations("ABCDEFGHIJK", 2))
        ]
        huge = "R(" + ",".join(["x"] * 60) + ")"
        cases = [
            (needs_eleven, "false", "bounded"),
            (["P(A)", "not P(B)"], huge, "table_limit"),
            ([" iff ".join(["P"] * 80)], "Q", "work_limit"),
        ]
        for axioms, goal, why in cases:
            result = self.check(axioms, goal)
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["model_search"], why)
            self.assertNotIn("counterexample", result)
            if why == "bounded":
                self.assertIn("10 objects", result["message"])
        with patch("counterexample.MAX_WORK", 1), patch("relational.MAX_EXPANSION", 1):
            self.assertEqual(self.check([EACH], SHARED)["model_search"], "work_limit")
        with patch("counterexample.verify_model", return_value=False):
            self.assertEqual(self.check([EACH], SHARED)["model_search"], "unverified")
        truth = self.check(
            ["P", "P implies Q"], "Q", strategy="breadth_first", max_iterations=1
        )
        self.assertEqual(
            (truth["status"], truth["reason"]), ("unknown", "iteration_limit")
        )

    def test_relational_fallback_checks_original_input(self):
        # Force the first search to yield. The second path must agree
        # with direct evaluation, including equality, shadowing and iff.
        with patch("counterexample.MAX_WORK", 1):
            for premises, goal in [
                ([EACH], SHARED),
                (["forall x (P(x) iff not Q(x))", "exists x P(x)"], "forall x P(x)"),
                (["R or S", "not S"], "false"),
                (["forall x exists x (P(x) and x = x)"], "forall x P(x)"),
                (["exists x exists y x != y"], "false"),
            ]:
                with self.subTest(goal=goal):
                    result = self.check(premises, goal)
                    self.assertTrue(verify_model(**result["counterexample"]))
            with patch("counterexample.verify_model", return_value=False):
                result = self.check([EACH], SHARED)
                self.assertEqual(result["model_search"], "unverified")
                self.assertNotIn("counterexample", result)
            with patch("relational.MAX_VISITS", 0):
                self.assertEqual(self.check([EACH], SHARED)["status"], "unknown")
            # Pure relations exclude constants and functions. Functions
            # now have a separate table search when the first pass stops.
            self.assertEqual(self.check([], "P(A)")["status"], "unknown")
            result = self.check([], "forall x P(f(x))")
            self.assertTrue(verify_model(**result["counterexample"]))
            self.assertEqual(result["model_source"], "table_propagation")

    def test_large_models_can_have_aliases_and_unnamed_objects(self):
        names = "ABCDEFGHIJ"
        distinct = " and ".join(f"{a} != {b}" for a, b in combinations(names, 2))
        r = self.check([distinct, "Alias = A"], "R(Alias,J)")
        report = r["counterexample"]
        self.assertTrue(verify_model(**report))
        m = report["model"]
        self.assertEqual(m["size"], 10)
        self.assertEqual(m["constants"]["Alias"], m["constants"]["A"])
        self.assertEqual(len(set(m["constants"].values())), 10)
        m["constants"]["J"] = m["constants"]["A"]
        self.assertFalse(verify_model(**report))
        # 10 names + 100 binary cells + 20 unary cells exceed the table cap.
        r = self.check([distinct], "R(A,J) or P(A) or Q(J)")
        self.assertEqual((r["status"], r["model_search"]), ("unknown", "table_limit"))
        r = self.check(["not P(A)", "not P(B)", "A != B", "exists x P(x)"], "false")
        self.assertEqual(r["counterexample"]["model"]["size"], 3)

    def test_ten_objects_without_explicit_disequalities(self):
        names = "ABCDEFGHIJ"
        profiles = [
            " and ".join(
                ("" if i & (1 << bit) else "not ") + f"P{bit}({name})"
                for bit in range(4)
            )
            for i, name in enumerate(names)
        ]
        order = [
            "forall x not Before(x,x)",
            "Before(x,y) and Before(y,z) implies Before(x,z)",
            " and ".join(f"Before({a},{b})" for a, b in pairwise(names)),
        ]

        def after(n):
            return "step(" * n + "A" + ")" * n

        for premises, goal in [
            (profiles, "false"),
            (order, "Before(J,A)"),
            # Every shorter period dividing ten divides either two or five.
            ([f"{after(10)} = A"], f"{after(2)} = A or {after(5)} = A"),
        ]:
            with self.subTest(goal=goal):
                report = self.check(premises, goal)["counterexample"]
                self.assertEqual(report["model"]["size"], 10)
                self.assertTrue(verify_model(**report))

    def test_forced_literals_do_not_skip_a_deferred_guess(self):
        r = self.check(["P or Q", "P implies R", "not R", "not Q or S"], "false")
        self.assertTrue(verify_model(**r["counterexample"]))
        self.assertTrue(self.check(["P or Q", "P implies R", "not R"], "Q")["proved"])

    def test_functions_free_variables_and_eliminated_symbols(self):
        for axioms, goal in [
            (["P(f(A))"], "P(f(B))"),
            (["forall x R(x,f(x))"], "exists x R(x,x)"),
            (["P(P)", "P(B)"], "P(x)"),
            (["true or R(f(A))"], "false"),
            (["P implies Q", "Q"], "P"),
            ([], "false"),
        ]:
            with self.subTest(axioms=axioms, goal=goal):
                report = self.check(axioms, goal)["counterexample"]
                self.assertTrue(verify_model(**report))
                self.assertNotIn("$", str(report))

    def test_all_1024_pairs_against_handwritten_interpretations(self):
        # Up to renaming there are two cases: A and B coincide or differ.
        worlds = [*interpretations(), *interpretations(0, 0)]
        counts = {"proved": 0, "counterexample": 0}
        for premise, goal in product(worlds[0], repeat=2):
            with self.subTest(premise=premise, goal=goal):
                result = self.check([premise], goal)
                if not any(w[premise] and not w[goal] for w in worlds):
                    # A bounded miss is insufficient. Demand a resolution proof.
                    self.assertEqual(result["status"], "proved")
                    self.assertEqual(result["steps"][-1]["clause"], "□")
                    counts["proved"] += 1
                    continue
                self.assertEqual(result["status"], "counterexample")
                model = result["counterexample"]["model"]
                names = model["constants"]
                tables = {t["name"]: t["values"] for t in model["predicates"]}
                # Duplicate the sole object of a singleton world. Every copy
                # behaves identically, so these equality-free formulas agree.
                bits = []
                for name, length in [("P", 2), ("Q", 2), ("R", 4)]:
                    entries = tables.get(name, [False])
                    bits.extend(entries if len(entries) == length else entries * length)
                facts = world(bits, names.get("A", 0), names.get("B", 0))
                self.assertTrue(facts[premise])
                self.assertFalse(facts[goal])
                counts["counterexample"] += 1
        self.assertEqual(counts, {"proved": 106, "counterexample": 918})
