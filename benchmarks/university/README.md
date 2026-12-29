# University logic benchmark

**Can the prover explain why an argument fails when every two-person example makes it look valid?**

In [invalid-08](holdout.json), someone has both properties, someone lacks the first and someone lacks the second. The conclusion says someone lacks both. A counterexample needs three people. Give one both properties, one only the first and one only the second. Try [Two roles](../../README.md#try-a-university-exercise) to edit this model.

## Results

Each row in the JSON files asks one entailment question. All runs use the default hybrid strategy with counterexamples enabled. A rejection or an unknown counts as a miss.

| Cases | [7dad364](https://github.com/Taz33m/AutomatedReasoning/tree/7dad364) | Current | Proofs | Counterexamples |
| :--- | ---: | ---: | ---: | ---: |
| [Development](development.json) | 22/32 | 32/32 | 27 | 5 |
| [Calgary follow-up](holdout.json) | 18/27 | 27/27 | 4 | 23 |
| [Yale](yale.json) | 1/4 | 4/4 | 4 | 0 |
| [Challenge](challenge.json) | 9/10 | 10/10 | 1 | 9 |
| [After the freeze](final.json) | 21/23 | 23/23 | 9 | 14 |
| **Total** | **71/96** | **96/96** | **45** | **51** |

The [harder benchmark](harder) reports 70 further checks, a [16-case transfer test](harder/transfer.md), [13 algebra problems](harder/algebra.md), [ten table scaling problems](harder/sweep.md) and [eight matched equality checks](harder/identities.md).

The baseline rejected 24 inputs containing equality and returned unknown on `invalid-08`. Every decisive answer agreed with the expected result.

1. Adding identity rules and interpreting equality as object identity closed the ten development misses.
2. The first run on the 27 Calgary follow-ups and four Yale checks scored **26/31**. Four equivalences about uniqueness reached the 384-clause limit. Keeping the two directions separate in one resolution trace fixed those. Searching a third domain size solved `invalid-08`.
3. The challenge set scored **9/10** on first use. Giving concrete facts priority over general rules brought the remaining problem, `identity-D`, under the same clause cap. The first 73 questions are now regression tests.
4. With the engine frozen, nine more derivations and seven contingent sentences yielded **23/23** on first use. Each contingent sentence needs a model where it holds and one where it fails. These checks come from the same textbook. This small, selected sample cannot estimate success across a course.

## Beyond the course score

The printed goal in `identity-D` says two distinct objects cover every F or G. By itself that formula allows fewer than two members. The premises establish the missing lower bound. Can the engine also prove the conclusion when it explicitly requires both objects to belong?

These [three extra probes](probes/bounds.json) were written after the 96 checks. The [frozen version](https://github.com/Taz33m/AutomatedReasoning/tree/5445e4d) hit the 384-clause limit on both stronger goals. The unit-preference strategy now defers pairs where both clauses have more than two literals, ignoring the case selector. It revisits these pairs when shorter inferences run out.

| Probe | Expected | Current result |
| :--- | :--- | :--- |
| `exact-iff` uses a biconditional to describe the union | Proof | Proved in 324 generated clauses |
| `exact-members` asserts both memberships explicitly | Proof | Proved in 312 generated clauses |
| `four-objects` requires four pairwise distinct names | Counterexample | Checked counterexample with four objects |

Z3 confirmed all three expected outcomes. Run `python benchmarks/university/run.py --probes --csv` to reproduce the three results. The [harder benchmark](harder) extends this exercise from four objects to nine and records the minimum verified size for each case. Use `python benchmarks/university/oracle.py benchmarks/university/probes/bounds.json` for the separate Z3 check.

## Reproduce

Run from the repository root with Python 3.10+ and the [backend requirements](../../backend/requirements.txt) installed. No server or external solver is required.

```sh
python benchmarks/university/run.py
python benchmarks/university/run.py --csv > results.csv
python benchmarks/university/run.py --all
python -m unittest discover -s backend
```

To score the earlier version, use the same runner with a separate checkout. The baseline run exits 1 because it has misses. A shallow clone may need to fetch the earlier commit first.

```sh
git worktree add --detach ../reasoning-baseline 7dad364
python benchmarks/university/run.py --checkout ../reasoning-baseline
git worktree remove ../reasoning-baseline
```

[run.py](run.py) posts each problem to the Flask test client. It requires HTTP 200 and the expected status. It checks the original input and model for counterexamples and the final empty clause for proofs. The [test suite](../../backend/test_logic.py) also replays resolution and factoring steps against their parent clauses, treating input clauses and equality rules as given. It does not independently certify clausification. The CSV includes local elapsed milliseconds for diagnosis. Timing does not determine the score.

### Independent check

[oracle.py](oracle.py) has its own parser and uses Z3 with an uninterpreted, nonempty domain and no three-object cap. It checks whether the premises together with the negated goal are satisfiable. Run this optional check in an environment with Z3 installed.

```sh
python -m pip install z3-solver==5.5.0.0
python benchmarks/university/oracle.py benchmarks/university/*.json > audit.json
```

Z3 agreed with all 96 expected labels with a five-second limit per check. The command exits nonzero on a mismatch, unknown or error. The two engines share the transcribed formulas. Agreement checks those formulas and leaves room for transcription mistakes. Neither natural-language translation nor a student's line-by-line natural deduction proof is graded here.

## Sources

The Calgary cases and the two exact-cardinality probes adapt [*forall x* Calgary](https://forallx.openlogicproject.org/) by Aaron Thomas-Bolduc and Richard Zach, based on work by P. D. Magnus and Tim Button. The adaptations retain the [Creative Commons Attribution 4.0 license](https://creativecommons.org/licenses/by/4.0/). The links below pin the source edition. Constants are capitalized, scopes made explicit and connectives rewritten in the prover syntax. The workbench's **Two roles** uses descriptive names for the two predicates.

| IDs in source order | Exercise block |
| :--- | :--- |
| `argument` | [Basic rules for FOL, valid or invalid](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-prooffol.tex#L516-L603) |
| `conflict`, `conversion` | [Conversion of quantifiers, inconsistency and equivalence](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-prooffol.tex#L608-L933) |
| `identity-01` through `identity-10` | [Rules for identity, A](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-prooffol.tex#L935-L1092) |
| `joint`, `invalid` | [Using interpretations, C and D](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-interpretations.tex#L278-L319) |
| `unique`, `identity-D` | [Rules for identity, B through D](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-prooffol.tex#L1094-L1226) |
| `distinguish` | [Using interpretations, B](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-interpretations.tex#L200-L277) |
| `derive` | [Basic rules for FOL, nine derivations](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-prooffol.tex#L297-L424) |
| `contingent` | [Using interpretations, A](https://github.com/rzach/forallx-yyc/blob/bb86fe926ec3cd5d64255070c8f92ace8bf5cb7d/solutions/forallx-sol-interpretations.tex#L144-L199) |
| `yale` | [Yale CS 470, Problem Set 4](https://zoo.cs.yale.edu/classes/cs470/materials/hws/hw4/hw4ans.html), Russell and Norvig, *Artificial Intelligence: A Modern Approach*, 3rd ed., 8.3 and 8.6(a–c). Predicate names shortened. |

A goal of `false` tests inconsistency. A counterexample to that goal witnesses joint satisfiability. Equivalence uses `iff`, so a counterexample distinguishes the pair. The three formulations of uniqueness in part C yield three pairwise tests. For `invalid-05`, the adjacent arguments `xd` are read as `x,D`. In `invalid-06` each quantifier binds its own operand. For `identity-D`, the printed goal requires two distinct objects covering all members of the union.
