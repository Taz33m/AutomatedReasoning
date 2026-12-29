# Harder logic benchmarks

[Results by case](results.csv) · [Reproduce the runs](#how-to-reproduce) · [Search limits](#what-can-still-fail)

| Block | [Before equality search](https://github.com/Taz33m/AutomatedReasoning/tree/59a6f77) | [First equality solver](https://github.com/Taz33m/AutomatedReasoning/tree/7b140c5) | Current |
| :--- | ---: | ---: | ---: |
| [Scaling](scaling.json) | 20/24 | 24/24 | 24/24 |
| [Pelletier 18–47](pelletier.md) | 30/30 | 30/30 | 30/30 |
| [Course variants](held.md) | 16/16 | 16/16 | 16/16 |
| **Original harder suite** | **66/70** | **70/70** | **70/70** |
| [Dinner transfer](transfer.md) | 16/16 | 16/16 | 16/16 |
| [Finite algebra](algebra.md) | 10/13 | 13/13 | 13/13 |
| [Schedules and buffers](sweep.md) | 10/10 | 10/10 | 10/10 |
| [Equality controls](identities.md) | 4/8 | **7/8** | 8/8 |

These 117 rows, the [96 university questions](../README.md) and the [three probes](../probes/bounds.json) comprise the 216-row regression suite. The table shows the score for each revision on the same questions. A blank in the historical CSV means the case was unmeasured for that revision.

## The seven previous misses

The first four needed a larger model. Each of `names-9`, `profiles-9`, `order-9` and `orbit-9` now has a checked nine-object witness. The solver groups ground facts by the last name they introduce, so an impossible assignment to earlier names can fail before the next name is chosen. [Tests](../../../backend/test_counterexample.py) also cover ten objects, including aliases, functional cycles and transitive orders.

The three remaining questions needed proofs. The [equality search](../../../backend/equations.py) groups terms known to be equal and records a reason whenever it merges two groups. If a required inequality joins terms in the same group, it traces the path between them. Each replacement inside a function is justified one argument at a time. The ordinary ground resolver reconstructs a contradiction and the [replay checker](../../../backend/verify_ground.py) verifies the resulting steps.

| Algebra question | Replayable proof | What the proof uses |
| :--- | ---: | :--- |
| Modular interval return | 80 steps | Order assumptions, absorption and the modular identity |
| Modular orthogonal projection | 26 steps | The modular identity applied to a complement |
| Involutory products | 87 steps | Associativity, identity and the law that every element is its own inverse |

See the [derivations and controls](algebra.md#why-the-four-strengthened-cases-follow). The [eight new questions](identities.md) were held apart during development. The first attempt missed only `eq-dial-a`. Letting single-variable equations use arbitrarily nested **input** terms within the parser limits solved that case in 45 steps. The score after that change is a regression result.

## Why a five-object model was hard to find

The original search exhausted its work allowance trying values for meet and join. Both tables fit in 50 cells. When an equation related two unknown cells, the search could still guess their values independently and discover a conflict later.

The [table solver](../../../backend/table_search.py) keeps a set of possible values for each cell. For example, if an axiom requires `meet(x,join(x,y)) = x`, any value of `join(x,y)` that would make the meet impossible can be ruled out. A change triggers another look at every affected constraint. The solver checks a completed interpretation against the original formulas before accepting it.

The returned [pentagon](../../../README.md#two-failures-in-125-triples) differs from the diamond used in the [independent reference model](audit_held.py). Both satisfy all premises and refute the same law. Choose **Examples → Lattice distributivity** to step through the two failures in the pentagon.

## What transferred?

The algebra and table scaling sets were prepared separately and sealed before the first table solver saw them. On first use it answered **16/23**, up from 5/23. It found five new algebra counterexamples, including a seven-object Steiner quasigroup, and correctly handled all ten scheduling and buffer cases at their minimum sizes.

Four more algebra counterexamples followed after examining the misses. The solver now breaks symmetry between unnamed objects while filling operations, shares lookup rows between expressions and waits for multiple unknown arguments to settle before indexing a table. The eight-element ring uses both binary operations and all 128 available entries. The general limits on domain and certificate size stayed the same.

The [algebra audit](audit_algebra.py) supplies explicit models for the nine negative cases, checks that all four strengthened premise sets have models and asks Z3 to prove the four controls. The [scaling generator](make_sweep.py) supplies a separate checked construction at each size. The search sees only the formulas. Benchmark labels and reference tables stay outside the prover.

**Order sensitivity.** Reversing the premises and trying five seeded shuffles on each of the 19 new counterexample cases and the original lattice question gave 120/120 checked models. Some orders repeat. These checks count separately from the benchmark scores. The [small-table tests](../../../backend/test_table_search.py) also compare 64 pairs of laws against an exhaustive enumeration of all 16 binary operations on two elements.

## What can still fail?

The [model search](../../../backend/counterexample.py) and [checker](../../../backend/verify_model.py) stop at ten objects and 128 table entries. Eleven distinct names require a larger model. Even a ten-object model with ten named constants, a binary relation and two unary relations needs 130 entries. The [boundary tests](../../../backend/test_counterexample.py) require these cases to stay inconclusive.

The equality search only uses unconditional equations and ground inequalities. It first substitutes constants, then tries applications already present in the input. Equations with several variables get shallow applications in at most two positions. The budget allows 4,096 equation instances, 8,192 terms, up to 24 congruence passes per stage and 2,048 selected clauses within the ground search deadline. Equations that require inventing deeper terms may still be missed. An unsuccessful search never constitutes a proof.

## Earlier results

Open **Examples → Dinner for five** in the [workbench](../../../README.md#run-the-workbench) and choose **Try Dinner for six**. One more distinct guest changes a checked counterexample into a proof.

[Compare the formulas](held.json) · [Source and short argument](held.md#graphs) · [Results by case](results.csv)

| Block | [Original](https://github.com/Taz33m/AutomatedReasoning/tree/2c1938e) | [First engine](https://github.com/Taz33m/AutomatedReasoning/tree/1747e59) | [Before dinner](https://github.com/Taz33m/AutomatedReasoning/tree/a118741) | [Ground proofs](https://github.com/Taz33m/AutomatedReasoning/tree/a6eb906) | [Dinner follow-up](https://github.com/Taz33m/AutomatedReasoning/tree/21c778f) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| [Minimum domain size](scaling.json) | 0/24 | 20/24 | 20/24 | 20/24 | 20/24 |
| [Pelletier 18–47](pelletier.md) | 26/30 | 29/30 | 29/30 | 30/30 | 30/30 |
| [Harder course variants](held.md) | 3/16 | **6/16** | 11/16 | 14/16 | 15/16 |
| Total | 29/70 | 55/70 | 60/70 | 64/70 | **65/70** |
| [Separate transfer test](transfer.md) | — | — | 10/16 | **13/16** | 16/16 |

The earlier first-use scores were **6/16** for the course variants and **13/16** for the transfer test. Both sets were prepared separately and sealed before testing their respective solvers. Later scores include fixes informed by those cases. The questions share patterns, and the four-name scaling test repeats an earlier probe. Treat the totals as regression coverage. Every decisive answer matched its label.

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

## How to reproduce

Run from the repository root with the [backend dependencies](../../../backend/requirements.txt). The runner posts only the formulas and the request for counterexamples to the local Flask test client. It verifies the returned models, checks required sizes and replays ground proofs. A mismatch, error or unknown results in a nonzero exit code.

```sh
python benchmarks/university/run.py --all
python benchmarks/university/run.py --all --csv > current.csv
python -m unittest discover -s backend
python benchmarks/university/harder/check_orders.py
python benchmarks/university/harder/make_sweep.py
```

Use `--harder`, `--transfer`, `--algebra`, `--sweep` or `--identities` instead of `--all` to isolate a block. For a historical comparison keep the current runner and change the solver checkout. Expect one unknown on the first equality solver.

```sh
git worktree add --detach ../previous-prover 7b140c5
python benchmarks/university/run.py --identities --checkout ../previous-prover
git worktree remove ../previous-prover
```

The [regression tests](../../../backend/test_logic.py) check the remaining resolution derivations step by step and require a correct answer on every benchmark row. See [the algebra audit](algebra.md#reproduction) and [equality checks](identities.md#verification) for separate Z3 checks.

### How the answers were checked

**Scaling.** Each of four constructed families runs from four through nine objects. The expected minimum is specified before search. The name family requires pairwise distinct constants. The profile family assigns a different pattern of unary properties to each name. The orbit family requires the first return to A on application number n of a function. Any earlier repeated object would give an earlier return. The order family chains n names in a transitive irreflexive relation. A repetition would imply a self-loop. Witnesses of size n come from distinct labels, the listed profiles, an n-cycle and a strict linear order respectively.

**Pelletier.** This is a consecutive block of 30 theorems, with no invalid controls. [Source notes](pelletier.md) record the printed scopes, corrections and the independent Z3 retry for problem 37. An editorial choice on 25 follows the adjacent clause form and the Isabelle version. The engine receives only the formulas in [pelletier.json](pelletier.json).

**Course variants.** The [source notes](held.md) explain the adaptations of graph, relation, lattice and seating exercises. An independent parser and Z3 checked the labels. Five counterexample searches timed out in the unrestricted run. The [separate witness audit](audit_held.py) checks explicit models of all 16 premise sets, including all eight counterexamples, and excludes 62 smaller domain sizes. A premise model alone cannot establish a theorem. The unrestricted check confirmed all eight entailments.
