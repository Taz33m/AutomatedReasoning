# Pelletier 18–47

This development benchmark covers the two complete sections on predicate logic before the identity section of Francis Jeffry Pelletier’s [*Seventy-Five Problems for Testing Automatic Theorem Provers*](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=6), *Journal of Automated Reasoning* 2 (1986), 191–216. Problems 18–34 use monadic predicates. Problems 35–47 allow relations. The 30 cases test classical entailment over nonempty domains. Each published problem here is a theorem, so this block alone cannot measure false positives or countermodel quality. The results are reported separately from the held cases.

The JSON is an independent transcription of the natural formulas on printed pages 196–203. A horizontal inference line separates the premises in `axioms` from the conclusion in `hypothesis`. A standalone formula stays intact as a single goal. All variables are explicitly bound. Uppercase A, B and C denote individual constants, P in 21–23 is propositional, and digits in 47 replace subscripts. The cases include no clausal translations, proof steps or solver hints.

| Printed page | Problem statements |
| --- | --- |
| [196](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=6) | 18–22 |
| [197](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=7) | 23–26 |
| [198](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=8) | 27–29 |
| [199](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=9) | 30–32 |
| [200](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=10) | 33–37 |
| [201](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=11) | 38–43 |
| [202](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=12) | 44–46 |
| [203](https://www.sfu.ca/~jeffpell/papers/75ATPproblems86.pdf#page=13) | 47, Schubert’s Steamroller |

## Scope and corrections

Pelletier’s [1988 errata](https://www.sfu.ca/~jeffpell/papers/75ProblemsErrata.pdf), *Journal of Automated Reasoning* 4, 235–236, change problems 28, 34 and 40 in this range. Lawrence C. Paulson’s [Isabelle2021 FOL examples](https://www.isabelle.in.tum.de/website-Isabelle2021/dist/library/FOL/FOL-ex/Classical.html) provide a separate comparison for 18–46. The following choices matter for reproducing the formulas.

- **25.** The printed second premise places the negation on G alone, making the first three premises inconsistent. The clause beside it and Isabelle both support `∀x (F(x) → ¬(G(x) ∧ R(x)))`. This transcription follows that reading. This is an editorial choice beyond the published errata.
- **28.** In the corrected first premise, the outer universal covers the implication. The inner variable is renamed to y, giving `∀x (P(x) → (∀y Q(y)))`.
- **34.** The third occurrence of P in the 1986 formula becomes Q per the errata. The left inner equivalence compares existential and universal Q. The right compares existential and universal P. Isabelle’s variant swaps these two universal predicates. This file follows Pelletier’s 1988 correction.
- **35.** The inner x and y are renamed u and v to make their scope explicit.
- **38.** The first disjunction on the right has an unmatched parenthesis in print. Both quantified disjuncts bind z and w across the whole conjunction `P(z) ∧ R(x,w) ∧ R(w,z)`, consistent with the left side and Isabelle.
- **40.** The corrected consequent compares `F(z,y)` with `¬F(z,x)`.
- **47.** The formal premises and conclusion follow page 203. In particular, the conclusion quantifies a grain eaten by the second animal.

## Independent validation

Z3 5.5.0 checked all 30 labels with the independent parser in `benchmarks/university/oracle.py`. With the default solver and a 5,000 ms per-case limit, 29 proved directly and 37 timed out. Retrying the unmodified formulas for 37 in a fresh solver with `ematching=False` returned `unsat`. All 18 nonempty sets of premises were separately satisfiable, using the same fallback on 37. None of these checks used the prover under development.

To reproduce the independent retry from the project root with z3-solver installed, pass the path of this JSON file as the argument.

```sh
python - benchmarks/university/harder/pelletier.json <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, "benchmarks/university")
from oracle import Problem, z3

rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
row = next(r for r in rows if r["id"] == "pelletier-37")
p = Problem()
s = z3.Solver()
s.set(timeout=5000, ematching=False)
s.add(*(p.parse(a) for a in row["axioms"]))
s.add(z3.Not(p.parse(row["hypothesis"])))
print(s.check())
PY
```

For a direct check of 37, suppose Q is empty. The second premise forces P to hold on every pair, and then the first premise produces a pair in Q, contradicting the supposition. Thus Q is nonempty. The third premise yields R(x,x) for every x, so y = x supplies the requested witness.
