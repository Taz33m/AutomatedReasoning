"""Handwritten certificates exercise the checker without generating a proof."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from verify_ground import MAX_STEPS, verify_ground


def line(op, clause, first=None, second=None, pivots=(), **fields):
    return {
        "operation": op,
        "clause": clause,
        "parent1": first,
        "parent2": second,
        "pivots": pivots,
        "resolved_pivots": pivots,
        "substitutions": {},
        "renaming": {},
        "axiom_index": None,
        "source": None,
        **fields,
    }


def axiom(i, source, clause=None):
    return line("axiom", clause or source, source=source, axiom_index=i)


def contradiction(term, spelling=None):
    return [
        axiom(0, "P(x)"),
        axiom(1, "not P(x)", "¬P(x)"),
        line("instance", f"P({term})", 0, substitutions={"x": spelling or term}),
        line("instance", f"¬P({term})", 1, substitutions={"x": term}),
        line("resolution", "□", 2, 3, (f"P({term})", f"¬P({term})")),
    ]


class VerifyGroundTests(unittest.TestCase):
    def test_trivial_leaf(self):
        self.assertTrue(verify_ground(["false"], "Q", [axiom(0, "false", "□")]))
        goal = line("negated_goal", "□", source="true")
        self.assertTrue(verify_ground([], "true", [goal]))
        self.assertFalse(verify_ground([], "false", [goal]))
        self.assertFalse(verify_ground(["("], "true", [goal]))
        self.assertFalse(verify_ground([], "true", [goal, goal]))

    def test_primed_variables_and_collapsing_literals(self):
        source = "(forall x P(x)) or (forall x P(x))"
        steps = [
            axiom(0, source, "P(x) ∨ P(x′)"),
            line("negated_goal", "¬P(A)", source="P(A)"),
            line("instance", "P(A)", 0, substitutions={"x": "A", "x′": "A"}),
            line("resolution", "□", 1, 2, ("¬P(A)", "P(A)")),
        ]
        self.assertTrue(verify_ground([source], "P(A)", steps))
        steps[2]["substitutions"].pop("x′")
        self.assertFalse(verify_ground([source], "P(A)", steps))

    def test_identity(self):
        steps = [
            line("identity", "x = x", source="Reflexivity"),
            line("negated_goal", "A ≠ A", source="A = A"),
            line("instance", "A = A", 0, substitutions={"x": "A"}),
            line("resolution", "□", 2, 1, ("A = A", "A ≠ A")),
        ]
        self.assertTrue(verify_ground([], "A = A", steps))
        steps[0]["source"] = "Symmetry"
        self.assertFalse(verify_ground([], "A = A", steps))

    def test_case_selector(self):
        goal = "P iff P"
        steps = [
            line("negated_goal", clause, source=goal)
            for clause in ("P ∨ ¬$case", "¬P ∨ ¬$case", "P ∨ $case", "¬P ∨ $case")
        ] + [
            line("resolution", "¬$case", 0, 1, ("P", "¬P")),
            line("resolution", "$case", 2, 3, ("P", "¬P")),
            line("resolution", "□", 4, 5, ("¬$case", "$case")),
        ]
        self.assertTrue(verify_ground([], goal, steps))

    def test_resolvent_order_and_duplicates(self):
        axioms = ["P or Q or R", "not P or R or S", "not Q", "not R"]
        steps = [
            axiom(0, axioms[0], "P ∨ Q ∨ R"),
            axiom(1, axioms[1], "¬P ∨ R ∨ S"),
            axiom(2, axioms[2], "¬Q"),
            axiom(3, axioms[3], "¬R"),
            line("negated_goal", "¬S", source="S"),
            line("resolution", "Q ∨ R ∨ S", 0, 1, ("P", "¬P")),
            line("resolution", "R ∨ S", 5, 2, ("Q", "¬Q")),
            line("resolution", "S", 6, 3, ("R", "¬R")),
            line("resolution", "□", 7, 4, ("S", "¬S")),
        ]
        self.assertTrue(verify_ground(axioms, "S", steps))
        for text in ("R ∨ Q ∨ S", "Q ∨ R ∨ R ∨ S", "Q ∨ S", "□"):
            steps[5]["clause"] = text
            self.assertFalse(verify_ground(axioms, "S", steps))

    def test_signature_even_when_the_forgery_is_consistent(self):
        axioms = ["P(x)", "not P(x)"]
        self.assertTrue(verify_ground(axioms, "Q", contradiction("$d")))
        self.assertFalse(verify_ground(axioms, "Q", contradiction("A")))
        axioms += ["R(A, foo(B,C))", "exists x D(x)", "forall x exists y E(x,y)"]
        term = "foo($s2(A), $s1)"
        self.assertTrue(
            verify_ground(axioms, "Q", contradiction(term, term.replace(" ", "")))
        )
        for text in (
            "x",
            "R",
            "Z",
            "$d",
            "$s3",
            "$s2",
            "$s1(A)",
            "A(B)",
            "foo",
            "foo(A)",
            "foo(A, B, C)",
            "foo(A, x)",
            "foo(A, B)junk",
            "$case",
            "$s2(" * 24 + "A" + ")" * 24,
        ):
            with self.subTest(text=text):
                self.assertFalse(verify_ground(axioms, "Q", contradiction(text)))

    def test_reject_non_ground_resolution(self):
        steps = contradiction("x")[:2] + [
            line("resolution", "□", 0, 1, ("P(x)", "¬P(x)"))
        ]
        self.assertFalse(verify_ground(["P(x)", "not P(x)"], "Q", steps))

    def test_opposite_signs_require_the_same_atom_in_both_parents(self):
        axioms = ["P(A)", "not P(B)"]
        for pivot in ("¬P(A)", "¬P(B)"):
            steps = [
                axiom(0, axioms[0]),
                axiom(1, axioms[1], "¬P(B)"),
                line("resolution", "□", 0, 1, ("P(A)", pivot)),
            ]
            self.assertFalse(verify_ground(axioms, "Q", steps))

    def test_tampering(self):
        axioms = ["P(x)", "not P(x)"]
        steps = contradiction("$d")
        self.assertTrue(verify_ground(axioms, "Q", json.loads(json.dumps(steps))))
        for index, changes in (
            (0, {"source": "P(y)"}),
            (0, {"axiom_index": False}),
            (1, {"parent1": 0}),
            (2, {"operation": "factoring"}),
            (2, {"parent2": 1}),
            (2, {"parent1": False}),
            (2, {"substitutions": {"x": "$d", "y": "$d"}}),
            (2, {"substitutions": {"x": None}}),
            (2, {"pivots": ("P(x)",)}),
            (2, {"clause": "Q"}),
            (4, {"parent1": -3}),
            (4, {"parent1": 2.0}),
            (4, {"parent2": 4}),
            (4, {"parent2": 2}),
            (4, {"source": "Q"}),
            (
                4,
                {"pivots": ["¬P($d)", "P($d)"], "resolved_pivots": ["¬P($d)", "P($d)"]},
            ),
            (4, {"resolved_pivots": []}),
            (4, {"substitutions": {"x": "$d"}}),
            (4, {"renaming": {"x": "y"}}),
            (4, {"extra": True}),
        ):
            with self.subTest(index=index, changes=changes):
                bad = steps.copy()
                bad[index] = {**bad[index], **changes}
                self.assertFalse(verify_ground(axioms, "Q", bad))
        for bad in ([], None, [None], [{}], steps[:1], steps[:-1]):
            self.assertFalse(verify_ground(axioms, "Q", bad))

    def test_length_limit_is_inclusive(self):
        axioms = ["P", "P implies Q", "Q implies P"]
        steps = [
            axiom(0, "P"),
            axiom(1, axioms[1], "¬P ∨ Q"),
            axiom(2, axioms[2], "¬Q ∨ P"),
            line("negated_goal", "¬Q", source="Q"),
        ]
        parent = 0
        for i in range(MAX_STEPS - 5):
            left, right = ("Q", "P") if i % 2 else ("P", "Q")
            steps.append(
                line("resolution", right, parent, 1 + i % 2, (left, "¬" + left))
            )
            parent = len(steps) - 1
        steps.append(line("resolution", "□", parent, 3, ("Q", "¬Q")))
        self.assertTrue(verify_ground(axioms, "Q", steps))
        longer = steps[:-1] + [
            line("resolution", "P", parent, 2, ("Q", "¬Q")),
            line("resolution", "Q", parent + 1, 1, ("P", "¬P")),
            line("resolution", "□", parent + 2, 3, ("Q", "¬Q")),
        ]
        self.assertFalse(verify_ground(axioms, "Q", longer))

    def test_cli(self):
        raw = json.dumps(
            {
                "axioms": ["P(x)", "not P(x)"],
                "hypothesis": "Q",
                "steps": contradiction("$d"),
            }
        )
        for data, expected in (
            (raw, 0),
            (raw.replace("$d", "$s1"), 1),
            (raw.replace('"x":', '"x": "A", "x":'), 1),
            ("{", 1),
        ):
            result = subprocess.run(
                [sys.executable, "-B", Path(__file__).with_name("verify_ground.py")],
                check=False,
                input=data,
                text=True,
                capture_output=True,
                timeout=5,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
