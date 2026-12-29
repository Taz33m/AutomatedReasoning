# Dinner theorem transfer suite

The 16 cases in `transfer.json` form eight matched pairs. Two pairs test variants of the dinner theorem. Six test other reasoning tasks. Each pair has one valid entailment and one countermodel. A failure to finish is inconclusive. Score both individual cases and the number of pairs answered correctly in full. The runner sends only the axioms and hypothesis to the solver.

The SHA-256 of the sealed JSON is `e3e2a8cddaf6eea49e03b54174ab34b894b718a2d86eceb3ce9964b92e943aca`.

## Results

| Solver | Correct | Complete pairs |
| :--- | ---: | ---: |
| [Before dinner](https://github.com/Taz33m/AutomatedReasoning/tree/a118741) | 10/16 | 4/8 |
| [First ground solver](https://github.com/Taz33m/AutomatedReasoning/tree/a6eb906) | 13/16 | 6/8 |
| After examining the misses | 16/16 | 8/8 |

The first ground solver added proofs for 07, 13 and 14. Cases 04, 09 and 16 remained unknown. Extending substitution to witness terms in predicates settled 04. Checking models suggested by ground search settled 09 and 16. Only the middle row measures the new solver on first exposure. These are constructed variants. [Results by case](results.csv) include proof lengths and model sizes.

Run `python benchmarks/university/run.py --transfer` with the backend dependencies installed. The [reproduction instructions](README.md#how-to-reproduce) explain how to compare revisions.

## Independent checks

All sixteen predictions matched the repository's independent first-order oracle with Z3 5.5.0 and a 5,000 ms limit per case. Additional oracle checks found models for every premise set and for every negated hypothesis in isolation. The grammar and clause converter accepted all cases. The longest formula has 71 tokens and the largest input has seven premises. The target solver was never run during preparation.

Run the following from `AutomatedReasoning` to reproduce the verdicts.

```sh
python benchmarks/university/oracle.py --timeout-ms 5000 benchmarks/university/harder/transfer.json
```

## Proofs and countermodels

The numbers below are the suffixes of case IDs. Models use ordinary first-order identity. Distinct names may denote the same object. Unlisted predicate instances in the countermodels are false. Functions can take arbitrary values on unspecified inputs.

### Six witnesses and five witnesses

**13 proved.** Choose six distinct witnesses. Color each unordered pair according to whether the symmetric link holds. At any vertex at least three of the five incident edges have one color. An edge of that color among the three neighbors closes a triangle through the vertex. Otherwise the three neighbors form a triangle of the other color.

**10 counterexample.** Use the five vertices of a pentagon with links precisely along its sides in both directions. The sides form a 5-cycle and the diagonals form another 5-cycle. Neither has a triangle.

### Coverage with overlapping colors

**07 proved.** On the six named vertices select one available color per unordered pair. Symmetry makes each choice independent of orientation. The argument for 13 produces a monochromatic triangle. The premise forbids a Dye triangle, so all three edges carry Ink. This works even if some edges carry both colors.

**16 counterexample.** Arrange P, Q, R, S, U in cyclic order. Use Ink on sides and Dye on diagonals, in both directions. Add V with the same colors as U to P, Q, R and S. Leave the U–V edge blank. A triangle containing both U and V lacks an edge. Every other triple has the colors of a triple in the pentagon.

### Parcel destinations

**14 proved.** Choose one allowed destination for each of four distinct parcels. At most three destinations are available, so two parcels share one. Multiple destinations per parcel and coincident destination names do not invalidate this argument.

**05 counterexample.** Let P and Q denote the same parcel. Send M, N and P to Red, Blue and Gold respectively, with three distinct destinations and no other parcels or routes.

### Seat assignment

**11 proved.** A and B occupy North and South in some order. C cannot occupy North, so C takes East. D must then take West.

**15 counterexample.** Use four distinct people and four distinct seat names. Put A at North, B at South, and both C and D at East. Only the inequality between the last two assignments was removed.

### A least member

**04 proved.** There are one to three members. Totality makes the relation reflexive. Start with one member and compare the current candidate to each remaining member. Keep the candidate if it precedes the new member, otherwise replace it. Transitivity ensures that any replacement precedes all earlier members.

**09 counterexample.** Take three distinct members A, B, C, their three reflexive pairs, and the directed cycle A to B to C to A. Every pair is comparable and each member fails to precede one other member.

### Alternating truth values

**01 proved.** With Backup false, four alternations force Lime and Jade to agree. The last two clauses require at least one true and at least one false, which is impossible.

**06 counterexample.** Set Lime, Rose and Jade true. Set Plum, Teal and Backup false. The remaining endpoint clause allows both endpoints to be true.

### Dependent reviewers

**03 proved.** For each writer choose a paper by that writer, then a reviewer who read that paper. The conflict rule makes them distinct, and the composition rule relates that reviewer to the writer.

**08 counterexample.** Use four distinct objects. Ada wrote Essay and Bo wrote Poem. Both writers are reviewers. Ada read only Poem and Bo read only Essay. Set Reviewed to the two cross pairs. Each writer has a reviewer, yet neither reviewer qualifies for both writers.

### Extensionality of bins

**12 proved.** On round objects the color and size tests agree. All other objects fail both membership definitions. The two bins thus agree on every object, so extensionality identifies them. Substituting into the storage fact gives the result.

**02 counterexample.** Use distinct bins S and T, a vault and a single small, round, blue object. Put that object in both bins and store only S in the vault. Equal contents alone permit the two bins to remain distinct.
