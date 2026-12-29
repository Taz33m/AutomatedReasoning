# Finite algebra holdout

The sealed [13 cases](algebra.json) include nine counterexamples and four entailments. Each control adds one premise to a counterexample and keeps its goal. These are new formalizations and variations on published mathematics and model-finding exercises. The author did not run or inspect the target solver.

SHA-256 `ec7d158ef3b53288c31ae81a935c3b14f6df4019b3a8c6030ade576ed508aa49`

## Reproduction

Run from this directory with `z3-solver` installed in an audit environment. The application itself uses only Python for model search.

```sh
shasum -a 256 algebra.json
python -B audit_algebra.py
```

[The audit](audit_algebra.py) reconstructs all operation tables and checks the digest, closure of variables and formula limits. The standalone `backend/verify_model.py` evaluates the original quantified premises and goal for every model. The nine negative cases satisfy every premise and falsify the goal. Each control also has a nontrivial model of its premises. For the controls, `benchmarks/university/oracle.py` with Z3 5.5.0 confirmed that each conjunction of premises and negated goal is unsatisfiable over arbitrary nonempty domains. All 13 checks passed.

Model sizes below describe the witnesses. No minimality claim is needed. Unrestricted Z3 model discovery was inconclusive on eight negatives in a separate exploratory run with 1 second per check and a 3-second process cap. The explicit models avoid those timeouts.

## Counterexamples and sources

IDs omit the shared `alg-` prefix. Numbers in the lattice witnesses label elements. Their order comes from the specified comparisons.

| ID | Size | Construction and failure |
| --- | ---: | --- |
| `interval-return` | 5 | Take the pentagon with 0 < 1 < 2 < 4 and 0 < 3 < 4. For (x,y,z) = (1,3,2), the return map yields 2. This adapts [Martin, Theorem 1.4.2(2)](https://jlmartin.ku.edu/CombinatoricsNotes.pdf#page=22) with modularity omitted. |
| `ortho-projection` | 6 | On 0 < 1 < 2 < 5 and 0 < 3 < 4 < 5 use dual(x) = 5 − x. At x = 1 and y = 2 the two sides are 1 and 2. This translates the denial in [McCune’s ol-oml](https://www.cs.unm.edu/~mccune/otter/mace2-examples/lattice/ol-oml.in) into a universal goal. |
| `modular-ortho-distribution` | 6 | Give four incomparable atoms a common bottom and top. Pair the atoms under duality and swap the bounds. Any three distinct atoms give x on the left and bottom on the right. This adapts [McCune’s mol-ba](https://www.cs.unm.edu/~mccune/otter/mace2-examples/lattice/mol-ba.in). |
| `heyting-prelinearity` | 5 | Use the sets encoded by masks 0, 1, 2, 3 and 7. The residual of y into z is the largest set whose intersection with y lies in z. Masks 1 and 2 give residuals whose union is 3. This tests the extra [Gödel prelinearity law](https://math.chapman.edu/~jipsen/talks/Cagliari2024/Jipsen2024Intro2RL.pdf#page=18) in a Heyting algebra. |
| `steiner-translation` | 7 | On the seven nonzero three-bit vectors take vector addition for distinct inputs and fix the diagonal. At (1,2,4) the results are 7 and 6. This combines J. D. H. Smith’s projective Steiner construction (§1.3, 4LQR.pdf) with [the LOOPS distributivity test, §7.3](https://docs.gap-system.org/pkg/loops/doc/manual.pdf#page=39). |
| `latin-reflections` | 5 | Use act(x,y) = 2y − x modulo 5. The values at (0,1) and (1,0) are 2 and 4. This is a new commutativity test adding bijectivity in the second input to [Joyce’s involutory quandle laws, §1.2](https://mathcs.clarku.edu/~djoyce/quandles/aaatswatkt.pdf#page=10). |
| `central-squares` | 8 | Use the symmetries of a square. Every square is the identity or a half turn. A reflection and a quarter turn fail to commute. This strengthens [Mace4’s group2](https://www.cs.unm.edu/~mccune/prover9/examples/2009-11A/mace4-misc/group2.in) with central squares and a fourth-power law. |
| `triangular-ring` | 8 | Use the upper triangular two-by-two matrices over the two-element field. E₁₁E₁₂ = E₁₂ while E₁₂E₁₁ = 0. This variation of [Mace4’s unital ring](https://www.cs.unm.edu/~mccune/prover9/examples/2009-11A/mace4-misc/noncommutative-ring.in) uses characteristic two and a quantified unit. Two binary tables use exactly 128 entries. |
| `inverse-monoid-projections` | 6 | Adjoin the identity to the four matrix units and the zero matrix, with transpose as reversal. Projections commute with each other. Choose x = E₁₁ and y = E₁₂ to refute centrality. This is a new variation on [the Brandt semigroup and its projections](https://epublications.marquette.edu/mscs_fac/157/). |

## Why the four strengthened cases follow

- **modular-interval-return**. The guards mean y ∧ z ≤ x ≤ z. Substitute x ∨ z = z in the modular identity to obtain (x ∨ y) ∧ z = x ∨ (y ∧ z) = x.
- **modular-ortho-projection**. In [the equational modular law](https://www.cs.unm.edu/~mccune/otter/mace2-examples/lattice/lt-ml.in), substitute dual(x) for the middle variable. The right side becomes Top ∧ (x ∨ z) = x ∨ z.
- **medial-steiner-translation**. In the medial identity use the four arguments x, x, y, z. Idempotence reduces the first inner product to x.
- **involutory-products**. Every element is its own inverse. The inverse of xy is also yx by associativity, so uniqueness of inverses gives xy = yx.
