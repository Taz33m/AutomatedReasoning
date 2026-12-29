"""
Benchmark tests for the theorem prover
Run with: python test_benchmarks.py
"""

import time

from inference_engine import HybridProver


def run_benchmark(name, axioms, hypothesis, expected_result=True):
    """Run a single benchmark test"""
    print(f"\n{'=' * 60}")
    print(f"Testing: {name}")
    print(f"{'=' * 60}")

    # Try with hybrid prover
    prover = HybridProver()
    start_time = time.time()
    result = prover.prove(axioms, hypothesis)
    end_time = time.time()

    elapsed_ms = (end_time - start_time) * 1000

    print("\nAxioms:")
    for i, axiom in enumerate(axioms, 1):
        print(f"  {i}. {axiom}")
    print(f"\nHypothesis: {hypothesis}")
    print(f"\nResult: {'✓ PROVED' if result['proved'] else '✗ NOT PROVED'}")
    print(f"Strategy Used: {result['strategy']}")
    print(f"Time: {elapsed_ms:.2f}ms")
    print(f"Iterations: {result['statistics']['iterations']}")
    print(f"Clauses Generated: {result['statistics']['clauses_generated']}")
    print(f"Max Clause Size: {result['statistics']['max_clause_size']}")

    # Verify expected result
    if result["proved"] == expected_result:
        print("\n✓ Test PASSED")
    else:
        print(f"\n✗ Test FAILED - Expected {expected_result}, got {result['proved']}")

    return {
        "name": name,
        "proved": result["proved"],
        "strategy": result["strategy"],
        "time_ms": elapsed_ms,
        "iterations": result["statistics"]["iterations"],
        "clauses": result["statistics"]["clauses_generated"],
        "passed": result["proved"] == expected_result,
    }


def main():
    """Run all benchmark tests"""
    print("\n" + "=" * 60)
    print("THEOREM PROVER BENCHMARK SUITE")
    print("=" * 60)

    results = []

    # Test 1: Socrates Mortality (Classic Syllogism)
    results.append(
        run_benchmark(
            "Socrates Mortality",
            ["forall x (Human(x) implies Mortal(x))", "Human(Socrates)"],
            "Mortal(Socrates)",
            expected_result=True,
        )
    )

    # Test 2: Transitivity
    results.append(
        run_benchmark(
            "Transitivity",
            [
                "forall x forall y forall z ((R(x, y) and R(y, z)) implies R(x, z))",
                "R(A, B)",
                "R(B, C)",
            ],
            "R(A, C)",
            expected_result=True,
        )
    )

    # Test 3: Animal Kingdom
    results.append(
        run_benchmark(
            "Animal Kingdom",
            [
                "forall x (Dog(x) implies Animal(x))",
                "forall x (Animal(x) implies LivingThing(x))",
                "Dog(Rex)",
            ],
            "LivingThing(Rex)",
            expected_result=True,
        )
    )

    # Test 4: Parent Relationship
    results.append(
        run_benchmark(
            "Parent Relationship",
            [
                "forall x forall y (Parent(x, y) implies Ancestor(x, y))",
                "forall x forall y forall z ((Ancestor(x, y) and Ancestor(y, z)) implies Ancestor(x, z))",
                "Parent(Alice, Bob)",
                "Parent(Bob, Charlie)",
            ],
            "Ancestor(Alice, Charlie)",
            expected_result=True,
        )
    )

    # Test 5: Mathematical Property
    results.append(
        run_benchmark(
            "Mathematical Property",
            [
                "forall x (Even(x) implies Integer(x))",
                "forall x (Integer(x) implies Real(x))",
                "Even(Four)",
            ],
            "Real(Four)",
            expected_result=True,
        )
    )

    # Test 6: Modus Ponens
    results.append(
        run_benchmark("Modus Ponens", ["P implies Q", "P"], "Q", expected_result=True)
    )

    # Test 7: Complex Logic
    results.append(
        run_benchmark(
            "Complex Logic",
            ["forall x (P(x) implies (Q(x) and R(x)))", "P(A)"],
            "R(A)",
            expected_result=True,
        )
    )

    # Test 8: Disjunction
    results.append(
        run_benchmark(
            "Disjunction Elimination", ["P or Q", "not P"], "Q", expected_result=True
        )
    )

    # Summary
    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)
    print(
        f"\n{'Test Name':<30} {'Result':<10} {'Time (ms)':<12} {'Clauses':<10} {'Strategy':<20}"
    )
    print("-" * 90)

    total_time = 0
    passed = 0

    for r in results:
        status = "✓ PASS" if r["passed"] else "✗ FAIL"
        print(
            f"{r['name']:<30} {status:<10} {r['time_ms']:>10.2f} {r['clauses']:>10} {r['strategy']:<20}"
        )
        total_time += r["time_ms"]
        if r["passed"]:
            passed += 1

    print("-" * 90)
    print(f"\nTotal Tests: {len(results)}")
    print(f"Passed: {passed}/{len(results)}")
    print(f"Total Time: {total_time:.2f}ms")
    print(f"Average Time: {total_time / len(results):.2f}ms")

    if passed == len(results):
        print("\n✓ ALL TESTS PASSED!")
    else:
        print(f"\n✗ {len(results) - passed} TEST(S) FAILED")

    print("\n" + "=" * 60)

    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
