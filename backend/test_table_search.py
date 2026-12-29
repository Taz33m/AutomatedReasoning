"""Independent small-table checks and integration tests for model search."""

import json
import unittest
from itertools import product
from pathlib import Path
from unittest.mock import patch

from counterexample import Search, decide, find_counterexample
from inference_engine import parse_problem
from logic_parser import LogicParser
from table_search import Limit, Tables
from verify_model import evaluate_model, verify_model

HERE = Path(__file__).resolve().parents[1] / "benchmarks/university/harder"
LATTICE = next(
    row
    for row in json.loads((HERE / "held.json").read_text())
    if row["id"] == "lattice-distribution"
)


def at_size(axioms, goal, size):
    formulas, arities, names = parse_problem(axioms, goal)
    parser = LogicParser()
    clauses = [
        c
        for i, formula in enumerate(formulas)
        for c in parser.convert(formula, negate=i == len(axioms))
    ]
    cells = Tables(size).solve(clauses)
    if cells is None:
        return None
    search = Search([], size)
    search.cells = cells
    return search.export(arities, names)


class TableTests(unittest.TestCase):
    def test_two_element_binary_operations(self):
        # All 16 binary operations on two elements. Compute the expected
        # truth values in Python without using the parser or model verifier.
        pairs = list(product(range(2), repeat=2))
        triples = list(product(range(2), repeat=3))
        laws = [
            ("forall x f(x,x) = x", lambda f: all(f(x, x) == x for x in range(2))),
            (
                "forall x forall y f(x,y) = x",
                lambda f: all(f(x, y) == x for x, y in pairs),
            ),
            (
                "forall x forall y f(x,y) = f(y,x)",
                lambda f: all(f(x, y) == f(y, x) for x, y in pairs),
            ),
            (
                "forall x forall y forall z f(x,f(y,z)) = f(f(x,y),z)",
                lambda f: all(f(x, f(y, z)) == f(f(x, y), z) for x, y, z in triples),
            ),
            (
                "forall x forall y f(f(x,y),f(y,x)) = x",
                lambda f: all(f(f(x, y), f(y, x)) == x for x, y in pairs),
            ),
            (
                "exists x forall y f(x,y) != y",
                lambda f: any(all(f(x, y) != y for y in range(2)) for x in range(2)),
            ),
            (
                "forall x exists y f(x,y) = y",
                lambda f: all(any(f(x, y) == y for y in range(2)) for x in range(2)),
            ),
            (
                "forall x forall y (f(x,y) = x or f(x,y) = y)",
                lambda f: all(f(x, y) in (x, y) for x, y in pairs),
            ),
        ]
        worlds = []
        for values in product(range(2), repeat=4):

            def operation(x, y, values=values):
                return values[2 * x + y]

            worlds.append([test(operation) for _, test in laws])
        for i, (premise, _) in enumerate(laws):
            for j, (goal, _) in enumerate(laws):
                with self.subTest(premise=premise, goal=goal):
                    model = at_size([premise], goal, 2)
                    self.assertEqual(
                        model is not None, any(w[i] and not w[j] for w in worlds)
                    )
                    if model is not None:
                        self.assertTrue(verify_model([premise], goal, model))

    def test_original_and_dual_laws(self):
        for rename in (False, True):
            premises = LATTICE["axioms"]
            goal = LATTICE["hypothesis"]
            if rename:
                # Drop the extra assumption that there is an incomparable pair.
                premises = [
                    s.replace("meet", "low").replace("join", "high")
                    for s in reversed(premises[:-1])
                ]
                goal = goal.replace("meet", "high").replace("join", "low")
            result = decide(premises, goal)
            self.assertEqual(result["model_source"], "table_propagation")
            self.assertEqual(result["counterexample"]["model"]["size"], 5)
            self.assertEqual(
                evaluate_model(**result["counterexample"]),
                [True] * len(premises) + [False],
            )

    def test_aliases_predicates_and_nested_arguments(self):
        premises = ["A = B", "P(h(A,A))", "not P(B)", "forall x h(x,x) != x"]
        model = at_size(premises, "P(h(h(A,A),h(B,B)))", 2)
        self.assertTrue(verify_model(premises, "P(h(h(A,A),h(B,B)))", model))
        self.assertEqual(model["constants"]["A"], model["constants"]["B"])
        self.assertIsNone(at_size(premises, "P(h(B,A))", 2))

    def test_limits_do_not_supply_a_verdict(self):
        for name in (
            "MAX_EXPANSION",
            "MAX_CELLS",
            "MAX_LINKS",
            "MAX_VISITS",
            "MAX_NODES",
        ):
            with (
                self.subTest(name=name),
                patch("table_search." + name, 0),
                self.assertRaises(Limit),
            ):
                at_size(["f(A)=A"], "P(A)", 2)
        args = LATTICE["axioms"], LATTICE["hypothesis"]
        with patch("counterexample.verify_model", return_value=False):
            self.assertEqual(find_counterexample(*args), (None, "unverified"))
        with patch("table_search.MAX_NODES", 0):
            self.assertEqual(find_counterexample(*args), (None, "work_limit"))
        with patch("table_search.Tables") as search:
            decide(["f(A)=B"], "f(A)=B", counterexamples=False)
            search.assert_not_called()
