# Equality holdout

These eight original exercises form four pairs. Each pair fixes the axioms and changes one part of the hypothesis. The [questions](identities.json) were prepared independently and sealed before the new prover ran. SHA-256 `fbf6093c0a79ee12d38be3b373354fa669ec76708608994d4ccdd77e0b35c1ff`.

| Revision | Correct answers | Complete pairs |
| :--- | ---: | ---: |
| [Before equality search](https://github.com/Taz33m/AutomatedReasoning/tree/59a6f77) | 4/8 | 0/4 |
| [First attempt](https://github.com/Taz33m/AutomatedReasoning/tree/7b140c5) | 7/8 | 3/4 |
| After allowing deeper inputs for single-variable equations | 8/8 | 4/4 |

The original solver found the four counterexamples. The first equality solver added proofs for intersection, tiles and record updates. The dial proof needed the inner terms of the composition as substitutions. See the [results](results.csv) and [checkout instructions](README.md#how-to-reproduce).

## Dial

For `eq-dial-a`, write F, N and P for flip, next and prev, with composition from right to left. Insert FF between the two N steps to get FNNF = (FNF)(FNF) = PP. Applying this to NNNx cancels PN twice and leaves Nx.

For `eq-dial-b`, take the compass directions in clockwise order. Next and prev move one step clockwise and counterclockwise respectively. Flip exchanges east and west and fixes north and south. At north the two sides give east and west.

## Intersection

For `eq-cap-b`, write cap as ∩. Reorder and regroup (c ∩ d) ∩ (a ∩ b) into d ∩ (a ∩ (b ∩ c)). The premises reduce this to d ∩ (a ∩ b) and then d ∩ a.

For `eq-cap-a`, use minimum on {0, 1}. With (a, b, c, d) = (1, 1, 0, 1), both premises hold and the conclusion equates 0 with 1.

## Tiles

For `eq-tile-a`, write tile as juxtaposition. By associativity and xyx = x, we have xz = x(z(xy)z) = (xzx)yz = xyz. Thus ac = (ab)c = (db)c = dc.

For `eq-tile-b`, use the first projection on {0, 1}. Take a = b = c = 0 and d = 1. Then ba = bd but ac differs from dc.

## Record updates

For `eq-stamp-b`, apply a stamp with Seal to both sides of the premise. Overwriting gives stamp(s,Seal) = stamp(t,Seal). Commute the outer stamp past paint on the left of the goal and overwrite the earlier stamp. The new equality now applies inside paint.

For `eq-stamp-a`, use ordered pairs of bits. Stamp copies the first bit from its second argument and paint copies the second bit from its second argument, each preserving the other bit of the first argument. Take s, t, x, z and Seal all equal to (0, 0) and y = (1, 0). The conclusion equates (1, 0) with (0, 0).

## Verification

Z3 5.5.0 matched all eight labels at 5,000 ms per check. Each formula is closed, with at most 54 tokens and four axioms per case. Run from this directory with `z3-solver` installed in an audit environment.

```sh
python ../oracle.py --timeout-ms 5000 identities.json
```

In the four concrete models above, all axioms and positive claims hold. The controls fail on 4 of 4, 1 of 16, 8 of 16 and 256 of 1,024 assignments respectively.
