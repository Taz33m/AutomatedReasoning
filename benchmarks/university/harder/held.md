# Held-out finite models

These sixteen first-order questions are new encodings of university exercises and variants. They form a small, deliberately difficult test. Several share premises or source material. Count related cases together when interpreting the results. No target solver was run during preparation.

For a proof, the minimum below is the smallest model of the premises. The entailment itself must hold over **all** nonempty domains, including infinite ones. For a counterexample, the minimum is the smallest model of the premises and the negated goal. Every premise set is satisfiable. Cells include all named constants and all visible function and predicate entries in the example model.

| ID | Expected | Minimum | Cells |
|---|---|---:|---:|
| independent-set | counterexample | 4 | 20 |
| independent-complement | proved | 4 | 20 |
| bipartite-triangle | proved | 4 | 20 |
| bipartite-coverage | counterexample | 6 | 42 |
| linkage-square | proved | 5 | 25 |
| linkage-degree | counterexample | 5 | 25 |
| party-5 | counterexample | 5 | 25 |
| party-6 | proved | 6 | 36 |
| representative-test | proved | 4 | 20 |
| class-rows | counterexample | 4 | 16 |
| dance-return | counterexample | 6 | 12 |
| dance-reverse | proved | 6 | 18 |
| lattice-order | proved | 4 | 32 |
| lattice-distribution | counterexample | 5 | 50 |
| seating-arrivals | proved | 5 | 40 |
| seating-orientation | counterexample | 5 | 40 |

## Sources, changes and answers

The links identify the underlying questions or definitions. All first-order encodings, individual variants and witness checks here were prepared specifically for this test.

### Graphs

Three pairs adapt [Stanford CS103, Problem Set 4](https://web.stanford.edu/class/archive/cs/cs103/cs103.1222/psets/ps4/). Edges are symmetric and loop-free throughout.

- **Independent sets.** Problem 1(ii) asks about domination by the complement. These variants require at least two vertices on either side and include the companion question about the chosen set. Each chosen vertex has a neighbor, and independence puts that neighbor outside. For the converse take the star with center 2 and leaves 0, 1, 3. Choose 0 and 1. Neither reaches 3 in one step.
- **Bipartite graphs.** Problem 4(ii) specializes here to walks of three edges, with at least two neighbors at each vertex. Every edge changes sides, so three edges cannot return to the starting side. A four-cycle realizes the premises. The extra question asks if every cross-part pair is adjacent. Opposite points of a six-cycle refute this. A missing cross-part edge requires at least three vertices per side because each endpoint has two other neighbors.
- **Linkage graphs.** Problem 2(i) forbids squares. These variants require a nonadjacent pair and include a question about maximum degree. Opposite distinct vertices of a square would share two neighbors. To see the size bound, take nonadjacent vertices with their common neighbor. Each of the two incident edges has its own third triangle vertex. These vertices must differ by uniqueness for the original pair. Two triangles meeting at a single vertex realize the five-vertex minimum, with degree four at the center.

**Party.** The [Dinner Party Problem by Francis E. Su et al., Harvey Mudd Math Fun Facts](https://math.hmc.edu/funfacts/dinner-party-problem/) supplies both thresholds. Each threshold requires *at least* five or six guests. The five-cycle and its complement are triangle-free. Among six, one guest has at least three acquaintances or at least three strangers. A pair of those three matching that relationship completes a triangle with the guest. Otherwise those three form a triangle of the other kind.

### Relations and functions

- **Representatives.** This variant of the definition in [Stanford CS103, Summer 2019, Problem Set 3, problem 2](https://web.stanford.edu/class/archive/cs/cs103/cs103.1198/assnFiles/pset3/Problem%20Set%203.pdf#page=6) requires at least two equivalence classes, each with at least two members. Select one member per class. Equal selections put both arguments in relation to that same member, so symmetry and transitivity relate the arguments.
- **Class rows.** The [last question of the same set](https://web.stanford.edu/class/archive/cs/cs103/cs103.1198/assnFiles/pset3/Problem%20Set%203.pdf#page=14) asks about distinct relation rows partitioning the domain. The variant adds a minimum row size of two and excludes the universal relation. The rows cover everything and any two overlapping rows agree. On two pairs, assign each object the opposite pair as its row. Reflexivity fails.
- **Dance.** This exercise combines the [permutation dance setting in problem 5](https://web.stanford.edu/class/archive/cs/cs103/cs103.1198/assnFiles/pset3/Problem%20Set%203.pdf#page=9) with [iterated injections in problem 5 of the other set](https://web.stanford.edu/class/archive/cs/cs103/cs103.1222/psets/ps4/). The alternating rows, return periods and reverse step are new. In a finite domain an injection permutes the dancers. Alternation forces even cycles, and two-step returns are forbidden. A six-cycle is the first way a four-step return can fail. When six steps restore everyone, both the reverse step and five forward steps have the same image under one forward step. Injectivity identifies them.

### Lattices and seating

- **Lattices.** [Reed Math 372, Week 13, Monday, pp. 1–2](https://people.reed.edu/~davidp/372/lectures/13mon-lecture.pdf) supplies the operations, distributive law and diamond example. The encoding uses the equational lattice axioms and requires an incomparable pair. Meet and join give two more distinct elements. If the meet is the first argument, join absorption and commutativity make the join the second, and dually for the converse. On four elements the resulting diamond is the subsets of a two-element set, hence distributive. Add a third middle element. For three distinct middle elements the left side of the distributive law is the first one, while the right side is bottom.
- **Seating.** This version retains the seating and arrival clues from [Dev Seth, Duke University Scholars Program, USPuzzle Contest 2](https://sites.duke.edu/dukeusp/2012/01/24/uspuzzle-contest-2-logic-puzzle/). It omits dish assignments and dietary clues. It interprets Beth and Elise as consecutive arrivals and the last guest as a man other than Carlos. An injective right-neighbor map on five people with no one- or two-cycles defines the table. Adam comes fourth, so Dan comes last. Beth and Elise cannot be the first two because those two are adjacent. Thus Carlos comes first. Adam must sit between Elise and Dan. If Elise came second, she would also need Carlos and Dan as neighbors, which is impossible. Beth therefore comes second. Both orientations work. In rightward order Adam, Dan, Beth, Carlos, Elise, the seat to Adam’s right belongs to Dan. The arrival order is Carlos, Beth, Elise, Adam, Dan.

## Independent checks

With Z3 5.5.0 and the separate parser in `benchmarks/university/oracle.py`, the unrestricted check at 5,000 ms per row agreed on all eight proofs and three counterexamples. It timed out on `bipartite-coverage`, `linkage-degree`, `class-rows`, `dance-return` and `lattice-distribution`. [The witness audit](audit_held.py) checks every model directly and uses finite enumeration with Z3 to exclude all 62 smaller nonempty sizes. The same parser reads the formulas in both checks. The lower bounds do not establish entailment.

To reproduce, run from the repository root with z3-solver installed.

```sh
python benchmarks/university/oracle.py benchmarks/university/harder/held.json
python benchmarks/university/harder/audit_held.py
```

The first command exits nonzero on timeouts. The second prints the model size, cell count and goal value for each row, then checks all lower bounds. Keep Python assertions enabled.
