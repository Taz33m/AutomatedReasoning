# Binary operation stress test

Both problem families are original exercises written for this evaluation. Each
has a smallest counterexample of every size from 4 through 8. The sizes refer
to the number of objects in the interpretation. They increase the number of
cells a solver must fill from 16 to 64. Search time need not increase at each
step.

Run `python3 -B make_sweep.py` to check all ten reference models with the
standalone verifier and compare the regenerated cases with `sweep.json`. An optional first argument
selects another copy of `backend/verify_model.py`. The generator's
`generate()` yields each benchmark record paired with its complete verifier
input. The solver receives only the premises and goal. Each model uses one
binary table and n constants, at most 72 entries in total. The labels A, B,
C, … denote 0, 1, 2, … in both constructions.

SHA-256 of the original JSON file is `33536f143c9114054b818ca1709d6cd27acfda855d5e2a3d763375a9916d81cf`.

## Fixtures

Two colleges each enter n teams with matching letter labels. Every team
plays every team from the other college once. The same labels identify the n
time slots. No team can play twice in one slot. Swapping the two team labels
preserves the slot, so enforcing the conflict rule for the first college also
covers the second. Team A from the first college plays each opponent in the
slot named for that opponent. B versus C is set for D. Must B versus B take
place in slot A?

The labels are explicitly distinct, giving the lower bound n. To build a
schedule, write the labels in order in the first row. Shift the previous row
one place to the left, wrapping around, for every subsequent row. Each row
contains every label once. Entry (i, j) is the label reached after i + j
steps from A around the list, so swapping i and j preserves the entry. B
versus C takes slot D, while B versus B takes C. This supplies a
counterexample with exactly n labels.

## Buffer

A device records how much space a batch fills. Merging batches is associative,
A is empty and B is a single unit. Adding a unit repeatedly from empty
visits the named states in order. Adding one more unit at the final state
leaves it unchanged. Must the device already have stopped registering new
units one step earlier?

Write s₀ through sₙ₋₁ for the named states and let T(x) = merge(x, B).
The identity law gives T(s₀) = s₁. The remaining transitions have
T(sᵢ) = sᵢ₊₁ until the final state, which is fixed. Falsifying the claim
requires the last two states to differ. If sᵢ = sⱼ for any i < j, applying
T another n − 2 − i times gives equality between the penultimate and final
states, since the later trajectory has already stopped. Thus all n states
are distinct in every counterexample.

A buffer of capacity n − 1 supplies the witness. Merge two counts by adding
them and clipping the result to capacity. Zero is neutral. Either grouping
of three nonnegative counts gives their total clipped to capacity, proving
associativity. Each new unit changes the count up to capacity, including
the last step. Associativity also forces all the unspecified cells of the
table in a minimum model, since merging a batch of j units has the same
effect as adding one unit j times.
