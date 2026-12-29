# Five guests can avoid a triangle. Six cannot.

Open **Examples → Dinner for five** in the [workbench](../../../README.md#run-the-workbench) and choose **Try Dinner for six**. One more distinct guest changes a checked counterexample into a proof.

[Compare the formulas](held.json) · [Source and short argument](held.md#graphs) · [Results by case](results.csv)

| Block | [Original](https://github.com/Taz33m/AutomatedReasoning/tree/2c1938e) | [First engine](https://github.com/Taz33m/AutomatedReasoning/tree/1747e59) | [Before dinner](https://github.com/Taz33m/AutomatedReasoning/tree/a118741) | [Ground proofs](https://github.com/Taz33m/AutomatedReasoning/tree/a6eb906) | Current |
| :--- | ---: | ---: | ---: | ---: | ---: |
| [Minimum domain size](scaling.json) | 0/24 | 20/24 | 20/24 | 20/24 | 20/24 |
| [Pelletier 18–47](pelletier.md) | 26/30 | 29/30 | 29/30 | 30/30 | 30/30 |
| [Harder course variants](held.md) | 3/16 | **6/16** | 11/16 | 14/16 | 15/16 |
| Total | 29/70 | 55/70 | 60/70 | 64/70 | **65/70** |
| [Separate transfer test](transfer.md) | — | — | 10/16 | **13/16** | 16/16 |

The two first-use scores are **6/16** for the course variants and **13/16** for the transfer test. Both sets were prepared separately and sealed before testing their respective solvers. Later scores include fixes informed by those cases. The questions share patterns, and the four-name scaling test repeats an earlier probe. Treat the totals as regression coverage. Every decisive answer matched its label.

## How the dinner proof works

All five earlier strategies reached the 384-clause limit. [Ground resolution](../../../backend/ground_resolution.py) takes the six witnesses required by the premise and substitutes them into universal rules. It explores choices about specific pairs, records which clauses force each consequence and combines conflicting branches by resolution. The same search works with any predicate names. It neither assumes that different names denote different objects nor requires the chosen terms to cover the domain.

The dinner run visited 39 search nodes. Its 215 retained steps comprise 19 input clauses, 66 substitutions and 130 resolutions ending in the empty clause. The [replay checker](../../../backend/verify_ground.py) reconstructs the input clauses and checks every inference. It shares parsing, clause conversion, Skolemization and equality rules with the prover.

A separate [test](../../../backend/test_ground_resolution.py) enumerates every undirected graph with labeled vertices, without using the formula parser or the prover. Exactly 12 of 1,024 five-guest graphs and **0 of 32,768** six-guest graphs avoid both kinds of triangle. The same test file varies the minimum from three through ten guests. The prover returns a checked model for three through five and a proof for six through ten.

## What else changed?

| Previously unknown | Current result |
| :--- | :--- |
| [Pelletier 34](pelletier.json) | A 124-step proof of the nested equivalence completes the block. |
| [Lattice order](held.md#lattices-and-seating) | A 61-step proof establishes the equivalence of the two order tests. |
| [Seating arrivals](held.md#lattices-and-seating) | A 239-step proof fixes the arrival order. |
| [Seating orientation](held.md#lattices-and-seating) | A checked five-person seating refutes the claimed orientation. |

The [transfer test](transfer.md) includes only two dinner-related pairs. The first version also proved that four parcels with three possible destinations must share a destination. The remaining misses exposed two gaps. A witness known to equal a name must be interchangeable with it in a relation. And an assignment that satisfies a subset of clauses can sometimes supply a counterexample. The follow-up tries those substitutions and builds a candidate interpretation, including aliases. It reports a counterexample only when the [model checker](../../../backend/verify_model.py) confirms every original premise and a false goal.

<details>
<summary>Earlier changes to the search</summary>

- **Larger models.** Raising the old cap from three to eight alone solved 8/24 scaling cases. Avoiding equivalent object renamings, resuming from the first unsettled row and propagating forced truth values brought this to 20/24. A failed budget at one size leaves larger sizes available.
- **Proof search.** Keeping both directions of a universally quantified equivalence separate solved Pelletier 43. The new literal selection strategy proved 38 and 47, including Schubert’s Steamroller. It restricts the literals that can cancel in a resolution step. Each of these five strategies gets at most 384 clauses and one second.
- **After the freeze.** For pure relations, the [fallback](../../../backend/relational.py) expands quantifiers over a fixed domain. It found checked models for bipartite coverage, linkage degree and class rows. Deferring general equality rules until simpler deductions have run helped prove the linkage square and representative questions. Neither engine uses the benchmark labels or Z3 at runtime.

</details>

## What is still open?

All five remaining cases returned **Unknown**. Each has a counterexample.

| Cases | Evidence | Next experiment |
| :--- | :--- | :--- |
| Four size-nine cases | Each requires nine objects. The model search and certificate format accept up to eight. | Measure the cost of larger tables separately from the number of objects. |
| [Lattice distribution](held.md#lattices-and-seating) | A five-element diamond refutes the law. The search reaches its work limit even though the two operation tables fit. | Propagate equalities while filling the meet and join tables. |

## How to reproduce

Run from the repository root with the [backend dependencies](../../../backend/requirements.txt). Each invocation scores the same JSON through the local Flask test client. Exit code 1 reports outstanding misses. Use `--csv` for each case’s status, final strategy clause count, model-search outcome, domain size and local timing.

```sh
python benchmarks/university/run.py --harder
python benchmarks/university/run.py --transfer
python benchmarks/university/run.py --harder --csv > current.csv
git worktree add --detach ../previous-prover a118741
python benchmarks/university/run.py --harder --checkout ../previous-prover --csv > before.csv
git worktree remove ../previous-prover
```

Use `a6eb906` in place of `a118741` to reproduce the first ground solver. Either checkout also works with `--transfer`. Run `python -m unittest discover -s backend` to replay proofs and check exported models. The [regression test](../../../backend/test_logic.py) permits an unknown on the five open cases and rejects a wrong answer on any case.

### How the answers were checked

**Scaling.** Each of four constructed families runs from four through nine objects. The expected minimum is specified before search. The name family requires pairwise distinct constants. The profile family assigns a different pattern of unary properties to each name. The orbit family requires the first return to A on application number n of a function. Any earlier repeated object would give an earlier return. The order family chains n names in a transitive irreflexive relation. A repetition would imply a self-loop. Witnesses of size n come from distinct labels, the listed profiles, an n-cycle and a strict linear order respectively.

**Pelletier.** This is a consecutive block of 30 theorems, with no invalid controls. [Source notes](pelletier.md) record the printed scopes, corrections and the independent Z3 retry for problem 37. An editorial choice on 25 follows the adjacent clause form and the Isabelle version. The engine receives only the formulas in [pelletier.json](pelletier.json).

**Course variants.** The [source notes](held.md) explain the adaptations of graph, relation, lattice and seating exercises. An independent parser and Z3 checked the labels. Five counterexample searches timed out in the unrestricted run. The [separate witness audit](audit_held.py) checks explicit models of all 16 premise sets, including all eight counterexamples, and excludes 62 smaller domain sizes. A premise model alone cannot establish a theorem. The unrestricted check confirmed all eight entailments.
