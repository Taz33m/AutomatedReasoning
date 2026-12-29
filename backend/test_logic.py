"""Regression checks for syntax, proof certificates, search bounds and HTTP."""

import json
import unittest
from itertools import product
from pathlib import Path

from api import app
from counterexample import decide
from inference_engine import STRATEGIES, HybridProver, InferenceEngine
from logic_parser import Clause, FormulaError, Literal, LogicParser, Term
from unification import Unification
from verify_ground import verify_ground
from verify_model import verify_model


class SyntaxTests(unittest.TestCase):
    def clauses(self, text):
        return list(map(str, LogicParser().parse(text)))

    def test_precedence_and_unicode(self):
        self.assertEqual(self.clauses("not P and Q or R"), ["¬P ∨ R", "Q ∨ R"])
        self.assertEqual(self.clauses("P implies Q implies R"), ["¬P ∨ ¬Q ∨ R"])
        self.assertEqual(self.clauses("∀x. A(x) → ¬B(x)"), ["¬A(x) ∨ ¬B(x)"])
        self.assertEqual(self.clauses("P ↔ Q"), ["¬P ∨ Q", "P ∨ ¬Q"])
        self.assertEqual(self.clauses("P ∨ ¬P"), [])
        self.assertEqual(self.clauses("⊥ ∧ ⊤"), ["□"])
        self.assertEqual(self.clauses("P(f(g(A), B), C)"), ["P(f(g(A), B), C)"])

    def test_no_skipped_or_trailing_tokens(self):
        for text in (
            "",
            "P)",
            "(P",
            "P(",
            "P Q",
            "P(x,)",
            "P($s1)",
            "P or",
            "P(x) = P(y)",
            "forall A P(A)",
            "P(x) and P",
            "bad",
            "Q()",
            "P # Q",
        ):
            with self.subTest(text=text), self.assertRaises(FormulaError):
                self.clauses(text)

    def test_renaming_is_capture_free(self):
        self.assertEqual(
            self.clauses("forall x exists y forall x R(x,y)"),
            ["R(x′, $s1(x))"],
        )
        self.assertEqual(
            self.clauses("(forall x P(x)) or (forall x Q(x))"), ["P(x) ∨ Q(x′)"]
        )
        parser = LogicParser()
        self.assertEqual(str(parser.parse("exists x P(x)")[0]), "P($s1)")
        self.assertEqual(str(parser.parse("exists x Q(x)")[0]), "Q($s2)")

    def test_unification_composes_and_rejects_cycles(self):
        x, y, a = Term("var", "x"), Term("var", "y"), Term("const", "A")
        fx = Term("func", "f", (x,))
        self.assertIsNone(Unification.unify(x, fx))
        self.assertIsNone(
            Unification.unify_literals(
                Literal("R", (x, y)), Literal("R", (y, fx), True)
            )
        )
        self.assertEqual(
            Unification.unify_literals(
                Literal("R", (x, y)), Literal("R", (y, a), True)
            ),
            {"x": a, "y": a},
        )


class SearchTests(unittest.TestCase):
    def check_replay(self, steps):
        """Check the actual pivots, bindings and residuals without running search."""
        self.assertTrue(steps[-1].clause.is_empty())
        needed = {len(steps) - 1}
        for i, step in reversed(list(enumerate(steps))):
            self.assertIn(i, needed)
            if step.operation in ("axiom", "negated_goal", "identity"):
                self.assertIsNone(step.parent1_idx)
                continue
            self.assertTrue(0 <= step.parent1_idx < i)
            needed.add(step.parent1_idx)
            first = steps[step.parent1_idx].clause
            remaining = list(first.literals)
            if step.operation == "resolution":
                self.assertTrue(0 <= step.parent2_idx < i)
                needed.add(step.parent2_idx)
                second = steps[step.parent2_idx].clause.substitute(step.renaming)
                self.assertFalse(first.get_variables() & second.get_variables())
                remaining.extend(second.literals)
                right = second
            else:
                self.assertEqual(step.operation, "factoring")
                right = first
            a = next(lit for lit in first.literals if str(lit) == step.pivots[0])
            b = next(lit for lit in right.literals if str(lit) == step.pivots[1])
            if step.operation == "resolution":
                self.assertEqual(
                    step.resolved_pivots,
                    (
                        str(a.substitute(step.substitutions)),
                        str(b.substitute(step.substitutions)),
                    ),
                )
                remaining.remove(a)
                remaining.remove(b)
                b = b.negate()
            self.assertEqual(
                a.substitute(step.substitutions), b.substitute(step.substitutions)
            )
            self.assertEqual(
                Clause(remaining).substitute(step.substitutions), step.clause
            )

    def test_university_benchmark(self):
        root = Path(__file__).resolve().parents[1] / "benchmarks/university"
        for group, count in [
            ("development", 32),
            ("holdout", 27),
            ("yale", 4),
            ("challenge", 10),
            ("final", 23),
        ]:
            rows = json.loads((root / f"{group}.json").read_text())
            self.assertEqual(len(rows), count)
            for row in rows:
                with self.subTest(exercise=row["id"]):
                    result = decide(row["axioms"], row["hypothesis"])
                    self.assertEqual(result["status"], row["expected"])
                    if result["strategy"] == "ground_resolution":
                        self.assertTrue(result["proved"])
                        self.assertTrue(
                            verify_ground(
                                row["axioms"],
                                row["hypothesis"],
                                [step.as_dict() for step in result["steps"]],
                            )
                        )
                    elif result["proved"]:
                        self.check_replay(result["steps"])
                    else:
                        model = result["counterexample"]["model"]
                        self.assertTrue(
                            verify_model(row["axioms"], row["hypothesis"], model)
                        )

    def test_exact_cardinality_probes(self):
        root = Path(__file__).resolve().parents[1] / "benchmarks/university/probes"
        cases = json.loads((root / "bounds.json").read_text())
        self.assertEqual(len(cases), 3)
        for case in cases:
            with self.subTest(case=case["id"]):
                result = decide(case["axioms"], case["hypothesis"])
                if case["id"] == "four-objects":
                    self.assertEqual(result["status"], "counterexample")
                    self.assertEqual(result["counterexample"]["model"]["size"], 4)
                    self.assertTrue(verify_model(**result["counterexample"]))
                else:
                    self.assertEqual(result["status"], "proved")
                    self.check_replay(result["steps"])

    def test_harder_exercises(self):
        root = Path(__file__).resolve().parents[1] / "benchmarks/university/harder"
        # A known miss is allowed to improve. A false decision always fails.
        open_cases = {
            "names-9",
            "profiles-9",
            "order-9",
            "orbit-9",
            "lattice-distribution",
            "transfer-04",
            "transfer-09",
            "transfer-16",
            "seating-orientation",
        }
        seen = set()
        for group, count in (
            ("scaling", 24),
            ("pelletier", 30),
            ("held", 16),
            ("transfer", 16),
        ):
            rows = json.loads((root / f"{group}.json").read_text())
            self.assertEqual(len(rows), count)
            for row in rows:
                key = row["id"]
                self.assertNotIn(key, seen)
                seen.add(key)
                with self.subTest(exercise=key):
                    result = decide(row["axioms"], row["hypothesis"])
                    if result["status"] == "unknown" and key in open_cases:
                        self.assertFalse(result["proved"])
                        self.assertNotIn("counterexample", result)
                        continue
                    self.assertEqual(result["status"], row["expected"])
                    if result["strategy"] == "ground_resolution":
                        self.assertTrue(result["proved"])
                        self.assertTrue(
                            verify_ground(
                                row["axioms"],
                                row["hypothesis"],
                                [step.as_dict() for step in result["steps"]],
                            )
                        )
                    elif result["proved"]:
                        self.check_replay(result["steps"])
                    else:
                        model = result["counterexample"]["model"]
                        self.assertTrue(
                            verify_model(row["axioms"], row["hypothesis"], model)
                        )
                        if "minimum" in row:
                            self.assertEqual(model["size"], row["minimum"])
        self.assertTrue(open_cases <= seen)

    def test_quantified_equivalence_shares_its_witness(self):
        # A counterexample to a universally quantified equivalence needs
        # both sides to disagree on the *same* object.
        axioms = ["P(A)", "not P(B)", "Q(A)", "not Q(B)"]
        r = decide(axioms, "forall x (P(x) iff Q(x))")
        self.assertEqual(r["status"], "counterexample")
        self.assertEqual(r["counterexample"]["model"]["size"], 3)
        self.assertTrue(verify_model(**r["counterexample"]))
        for goal in [
            "forall x (P(x) iff P(x))",
            "forall x (P(x) iff (not not P(x)))",
            "forall x forall x (P(x) iff P(x))",
            "forall x ((exists x P(x)) iff (exists z P(z)))",
        ]:
            result = decide([], goal)
            self.assertTrue(result["proved"])
            self.check_replay(result["steps"])

    def test_delayed_resolution_pairs_are_revisited(self):
        # Every clause excludes a different truth assignment. No initial
        # clause is short enough to resolve in the first pass.
        axioms = [
            " or ".join(parts)
            for parts in product(("P", "not P"), ("Q", "not Q"), ("R", "not R"))
        ]
        engine = InferenceEngine("unit_preference")
        proved, _, steps = engine.prove(axioms, "false")
        self.assertTrue(proved)
        self.check_replay(steps)

    def test_identity_proofs_and_case_split(self):
        for axioms, goal in [
            (["A = B", "R(A,B)"], "R(B,A)"),
            (["A = B", "B = C"], "C = A"),
            (["A = B"], "f(g(A)) = f(g(B))"),
            (["P(A)", "not P(B)"], "A != B"),
            ([], "(A = B) iff (B = A)"),
            ([], "A = A"),
        ]:
            with self.subTest(goal=goal):
                result = decide(axioms, goal)
                self.assertTrue(result["proved"], result["reason"])
                self.check_replay(result["steps"])
                self.assertTrue(any(s.operation == "identity" for s in result["steps"]))
        # Direct instantiation needs only the source and the negated goal.
        direct = decide(["forall x f(x) = x"], "f(A) = A")
        self.assertEqual(len(direct["steps"]), 3)
        self.check_replay(direct["steps"])
        for goal in ["A = B = C", "A == B", "A =", "x != P(A)", "P($case)"]:
            with self.subTest(goal=goal), self.assertRaises(FormulaError):
                decide([], goal)

    def test_every_example_with_every_strategy(self):
        examples = app.test_client().get("/api/examples").json["examples"]
        for strategy in STRATEGIES:
            engine = InferenceEngine(strategy)
            for ex in examples:
                with self.subTest(name=ex["name"], strategy=strategy):
                    proved, _, steps = engine.prove(ex["axioms"], ex["hypothesis"])
                    if ex["name"] == "Dinner for six" and not proved:
                        # The hybrid fallback handles this when the selected
                        # lifted strategy reaches its search limit.
                        self.assertIn(
                            engine.reason,
                            ("size_limit", "time_limit", "iteration_limit"),
                        )
                        continue
                    self.assertEqual(
                        proved,
                        ex["name"]
                        not in (
                            "Missing premise",
                            "Who trusts whom?",
                            "Two roles",
                            "Four seats",
                            "Dinner for five",
                        ),
                    )
                    if proved:
                        self.check_replay(steps)
                    if ex["name"] == "Conflicting axioms":
                        self.assertEqual(engine.reason, "inconsistent_axioms")
                        self.assertFalse(
                            any(s.operation == "negated_goal" for s in steps)
                        )

    def test_factoring_and_standardizing_apart(self):
        engine = InferenceEngine()
        proved, _, steps = engine.prove(["P(x) or P(y)", "not P(x) or not P(y)"], "Q")
        self.assertTrue(proved)
        self.assertIn("factoring", [s.operation for s in steps])
        self.check_replay(steps)
        proved, _, steps = engine.prove(["P(f(x))", "not P(x)"], "Q")
        self.assertTrue(proved)
        self.assertEqual(steps[-1].renaming, {"x": Term("var", "x′")})
        self.check_replay(steps)

    def test_budget_exhaustion_is_never_success(self):
        engine = InferenceEngine()
        engine.max_iterations = 1
        self.assertFalse(engine.prove(["P implies Q", "P"], "Q")[0])
        self.assertEqual(engine.reason, "iteration_limit")
        engine.max_seconds = 0
        self.assertFalse(engine.prove(["P"], "P")[0])
        self.assertEqual(engine.reason, "time_limit")
        for heavy in [
            " or ".join(f"(P{i} and Q{i})" for i in range(10)),
            " iff ".join(["P"] * 80),
        ]:
            result = HybridProver().prove([heavy], "R")
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["reason"], "size_limit")
        result = HybridProver().prove(["P(A)", "P(x) implies P(f(x))"], "Q")
        self.assertEqual(result["reason"], "size_limit")

    def test_propositional_entailment_matches_truth_tables(self):
        worlds = [
            {
                "P": p,
                "Q": q,
                "not P": not p,
                "P and Q": p and q,
                "P or Q": p or q,
                "P iff Q": p == q,
                "P implies Q": not p or q,
                "not P and Q": not p and q,
                "not (P iff Q)": p != q,
                "true": True,
                "false": False,
                "(P or Q) and not Q": (p or q) and not q,
                "P iff Q implies P": p == (not q or p),
            }
            for p, q in product((True, False), repeat=2)
        ]
        for axiom, goal in product(worlds[0], repeat=2):
            with self.subTest(axiom=axiom, goal=goal):
                expected = all(not w[axiom] or w[goal] for w in worlds)
                proved, _, steps = InferenceEngine().prove([axiom], goal)
                self.assertEqual(proved, expected)
                if proved:
                    self.check_replay(steps)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_bad_payload_returns_actionable_400(self):
        for body in [
            [],
            {},
            {"axioms": "P"},
            {"axioms": [1]},
            {"hypothesis": None},
            {"hypothesis": "P)"},
            {"axioms": ["P(x)"]},
            {"strategy": ["unit"]},
            {"strategy": "fake"},
            {"max_iterations": True},
            {"max_iterations": 0},
        ]:
            data = (
                {"axioms": ["P"], "hypothesis": "P", **body}
                if isinstance(body, dict) and body
                else body
            )
            with self.subTest(data=data):
                response = self.client.post("/api/prove", json=data)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json["status"], "invalid")
                self.assertNotIn("traceback", response.json)
        bad = self.client.post(
            "/api/prove", json={"axioms": ["P", "Q("], "hypothesis": "P"}
        )
        self.assertEqual(bad.json["field"], "axioms.1")
        self.assertEqual(bad.json["column"], 3)
        self.assertEqual(self.client.post("/api/prove", data="{}").status_code, 400)
        self.assertEqual(
            self.client.post(
                "/api/parse", json={"statement": "P" * 100000}
            ).status_code,
            413,
        )

    def test_status_and_trace(self):
        response = self.client.post(
            "/api/prove", json={"axioms": [], "hypothesis": "P or not P"}
        )
        self.assertEqual(response.json["status"], "proved")
        self.assertEqual(response.json["steps"][-1]["clause"], "□")
        result = self.client.post(
            "/api/prove",
            json={
                "axioms": ["P", "P implies Q"],
                "hypothesis": "Q",
                "max_iterations": 1,
                "strategy": "breadth_first",
            },
        ).json
        self.assertEqual(result["reason"], "iteration_limit")
        self.assertFalse(result["proved"])
        self.assertEqual(result["status"], "unknown")
        result = self.client.post("/api/parse", json={"statement": "P(f(A, B))"}).json
        self.assertEqual(result["clauses"], ["P(f(A, B))"])
