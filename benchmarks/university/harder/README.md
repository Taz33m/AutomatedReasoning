# Where the prover stops

**Five guests can avoid a triangle of mutual friends or mutual strangers. Six cannot.** Open **Examples → Dinner for five** to inspect the five-cycle. The prover finds it and checks all ten triples. The six-person question still reaches the proof limit. Both questions use the same goal. Only the minimum number of guests changes.

[See the two formulas](held.json) · [Why six is different](held.md#graphs) · [Compare all 70 results](results.csv)

| Block | [Before](https://github.com/Taz33m/AutomatedReasoning/tree/2c1938e) | [First engine](https://github.com/Taz33m/AutomatedReasoning/tree/1747e59) | After follow-up |
| :--- | ---: | ---: | ---: |
| [Minimum domain size](scaling.json) | 0/24 | 20/24 | 20/24 |
| [Pelletier 18–47](pelletier.md) | 26/30 | 29/30 | 29/30 |
| [Harder course variants](held.md) | 3/16 | **6/16** | 11/16 |
| Total | 29/70 | 55/70 | **60/70** |

The scaling and Pelletier blocks guided development. The 16 course variants were prepared separately and sealed before their first evaluation. Only their **6/16** score measures that first attempt. Their subsequent failures informed the next changes. The three blocks contain related questions, and the four-name test repeats the earlier probe. Treat the totals as regression coverage. All ten remaining misses returned **Unknown**. No decisive answer disagreed with a label.

## Which changes mattered?

- **Larger models.** Raising the old cap from three to eight alone solved 8/24 scaling cases. Avoiding equivalent object renamings, resuming from the first unsettled row and propagating forced truth values brought this to 20/24. A failed budget at one size leaves larger sizes available.
- **Proof search.** Keeping both directions of a universally quantified equivalence separate solved Pelletier 43. The new literal selection strategy proved 38 and 47, including Schubert’s Steamroller. It restricts the literals that can cancel in a resolution step. Each strategy still gets at most 384 clauses and one second. Hybrid now has a fifth strategy.
- **After the freeze.** For pure relations, the [fallback](../../../backend/relational.py) expands quantifiers over a fixed domain. It found checked models for bipartite coverage, linkage degree and class rows. Deferring general equality rules until simpler deductions have run helped prove the linkage square and representative questions. Neither engine uses the benchmark labels or Z3 at runtime.

## What is still open?

| Cases | Evidence | Next experiment |
| :--- | :--- | :--- |
| Four size-nine cases | All need nine objects. The current search and certificate format accept up to eight. | Measure the cost of larger tables separately from the number of objects. |
| [Pelletier 34](pelletier.json) | The nested equivalences reach 384 clauses. | Compare clause expansion with a translation that shares repeated subformulas. |
| [Six guests](held.md#graphs) | Every six-person graph has a triangle of friends or strangers. Resolution runs out of clauses. | Seek a checkable proof using the required six distinct witnesses. |
| [Lattice order and distribution](held.md#lattices-and-seating) | The order equivalence is valid. A five-element diamond refutes distribution. | Test equality rewriting and stronger propagation for function tables. |
| [Seating order and orientation](held.md#lattices-and-seating) | The arrival order is forced. The five-person seating works in either direction. | Propagate distinctness and adjacency jointly before guessing a permutation. |

The last four questions involve functions and have models of their premises with at most five objects. Changing the domain cap alone cannot address the work they require.

## How to reproduce

Run from the repository root with the [backend dependencies](../../../backend/requirements.txt). Each invocation scores the same JSON through the local Flask test client. Exit code 1 reports outstanding misses. Use `--csv` for each case’s status, final strategy clause count, model-search outcome, domain size and local timing.

```sh
python benchmarks/university/run.py --harder
python benchmarks/university/run.py --harder --csv > current.csv
git worktree add --detach ../previous-prover 2c1938e
python benchmarks/university/run.py --harder --checkout ../previous-prover --csv > before.csv
git worktree remove ../previous-prover
```

Use `1747e59` in place of `2c1938e` to reproduce the first engine. Run `python -m unittest discover -s backend` to replay proofs and check exported models. The [regression test](../../../backend/test_logic.py) permits an unknown on the ten open cases and rejects a wrong answer on any case.

### How the answers were checked

**Scaling.** Each of four constructed families runs from four through nine objects. The expected minimum is specified before search. The name family requires pairwise distinct constants. The profile family assigns a different pattern of unary properties to each name. The orbit family requires the first return to A on application number n of a function. Any earlier repeated object would give an earlier return. The order family chains n names in a transitive irreflexive relation. A repetition would imply a self-loop. Witnesses of size n come from distinct labels, the listed profiles, an n-cycle and a strict linear order respectively.

**Pelletier.** This is a consecutive block of 30 theorems, with no invalid controls. [Source notes](pelletier.md) record the printed scopes, corrections and the independent Z3 retry for problem 37. An editorial choice on 25 follows the adjacent clause form and the Isabelle version. The engine receives only the formulas in [pelletier.json](pelletier.json).

**Course variants.** The [source notes](held.md) explain the adaptations of graph, relation, lattice and seating exercises. An independent parser and Z3 checked the labels. Five counterexample searches timed out in the unrestricted run. The [separate witness audit](audit_held.py) checks explicit models of all 16 premise sets, including all eight counterexamples, and excludes 62 smaller domain sizes. A premise model alone cannot establish a theorem. The unrestricted check confirmed all eight entailments.
