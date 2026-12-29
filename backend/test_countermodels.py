"""Independent semantic checks for the resolution engine.

A and B name two distinct objects in these interpretations. A single
counterexample rules out a claimed proof. Failure to find one in this
small domain doesn't establish a theorem.
"""

import unittest
from itertools import product
from operator import and_, or_

from inference_engine import STRATEGIES, InferenceEngine


def interpretations():
    for bits in product((False, True), repeat=8):
        p, q = bits[:2], bits[2:4]
        r = [bits[4:6], bits[6:8]]
        yield {
            "P(A)": p[0],
            "P(B)": p[1],
            "Q(A)": q[0],
            "not P(A)": not p[0],
            "P(A) or P(B)": any(p),
            "P(A) iff P(B)": p[0] == p[1],
            "P(A) implies Q(A)": not p[0] or q[0],
            "exists x P(x)": any(p),
            "forall x P(x)": all(p),
            "not exists x P(x)": not any(p),
            "not forall x P(x)": not all(p),
            "forall x (P(x) implies Q(x))": all(not a or b for a, b in zip(p, q)),
            "exists x (P(x) and Q(x))": any(map(and_, p, q)),
            "forall x (P(x) or Q(x))": all(map(or_, p, q)),
            "(exists x P(x)) and (exists x Q(x))": any(p) and any(q),
            "(exists x P(x)) implies (forall y Q(y))": not any(p) or all(q),
            "R(A,B)": r[0][1],
            "R(A,A)": r[0][0],
            "not R(B,A)": not r[1][0],
            "forall x R(x,x)": r[0][0] and r[1][1],
            "exists x R(x,x)": r[0][0] or r[1][1],
            "exists x forall y R(x,y)": any(map(all, r)),
            "forall y exists x R(x,y)": all(map(any, zip(*r))),
            "forall x exists y R(x,y)": all(map(any, r)),
            "exists y forall x R(x,y)": any(map(all, zip(*r))),
            "forall x forall y R(x,y)": all(map(all, r)),
            "exists x exists y R(x,y)": any(map(any, r)),
            "forall x (P(x) implies (exists y R(x,y)))": all(
                not a or any(b) for a, b in zip(p, r)
            ),
            "exists x (P(x) and (forall y R(x,y)))": any(
                a and all(b) for a, b in zip(p, r)
            ),
            "exists x (P(x) and (exists x Q(x)))": any(p) and any(q),
            "forall x (P(x) or (exists x Q(x)))": all(p) or any(q),
            "forall x (P(x) iff Q(x))": p == q,
        }


class FiniteModelTests(unittest.TestCase):
    def test_no_proof_in_the_presence_of_a_countermodel(self):
        """Check all single-premise pairs refuted in at least one world."""
        worlds = list(interpretations())
        self.assertEqual(len(worlds), 256)
        checked = 0
        for premise, goal in product(worlds[0], repeat=2):
            witness = next(
                (i for i, w in enumerate(worlds) if w[premise] and not w[goal]), None
            )
            if witness is None:
                continue
            checked += 1
            for strategy in STRATEGIES:
                with self.subTest(
                    strategy=strategy, premise=premise, goal=goal, world=witness
                ):
                    engine = InferenceEngine(heuristic=strategy)
                    proved, message, _ = engine.prove([premise], goal)
                    self.assertFalse(proved, message)
                    self.assertEqual(engine.status, "unknown")
        self.assertEqual(checked, 913)

    def test_scope_and_term_structure(self):
        # These cases also prevent a vacuous engine that always returns unknown.
        cases = [
            (["P(f(A))"], "P(f(B))", False),
            (["P(f(f(A)))"], "P(f(A))", False),
            (["P(f(f(A)))"], "P(f(f(A)))", True),
            (["P(A)"], "P(x)", False),
            (["P(A)"], "exists x P(x)", True),
            (["R(A,B)"], "R(x,y)", False),
            (["forall x R(x,x)"], "R(A,B)", False),
            (["forall x R(x,f(x))"], "exists x R(x,x)", False),
            (["forall x R(x,f(x))"], "forall x exists y R(x,y)", True),
            (["exists x P(x)", "exists y Q(y)"], "exists z (P(z) and Q(z))", False),
            (["exists x P(x)", "exists x (not P(x))"], "Q(A)", False),
            (["exists x P(x)", "forall y (P(y) implies Q(y))"], "exists x Q(x)", True),
            (["exists x P(x)", "forall y (P(y) implies Q(y))"], "Q(A)", False),
            (["forall x (P(x) implies Q(f(x)))", "P(A)"], "Q(f(A))", True),
            (["forall x (P(x) implies Q(f(x)))", "P(A)"], "Q(f(B))", False),
            (["forall x (P(x) implies Q(f(x)))", "P(A)"], "Q(x)", False),
            (["forall x (P(x) implies Q(x))", "P(A) or P(B)"], "Q(A) or Q(B)", True),
            (
                [
                    "R(A,B)",
                    "R(B,C)",
                    "forall x forall y forall z ((R(x,y) and R(y,z)) implies R(x,z))",
                ],
                "R(A,C)",
                True,
            ),
            (
                [
                    "R(A,B)",
                    "R(B,C)",
                    "forall x forall y forall z ((R(x,y) and R(y,z)) implies R(x,z))",
                ],
                "R(C,A)",
                False,
            ),
            (["P(A)", "P(B)"], "forall x P(x)", False),
            (["P(A)", "P(A) implies Q(A)"], "Q(A)", True),
            (["P(A)"], "exists x (not P(x))", False),
            (["P(A)", "not P(A)"], "Q(B)", True),
        ]
        for axioms, goal, expected in cases:
            for strategy in STRATEGIES:
                with self.subTest(strategy=strategy, axioms=axioms, goal=goal):
                    engine = InferenceEngine(heuristic=strategy)
                    proved, message, _ = engine.prove(axioms, goal)
                    self.assertEqual(proved, expected, message)
                    self.assertEqual(engine.status, "proved" if expected else "unknown")


if __name__ == "__main__":
    unittest.main()
