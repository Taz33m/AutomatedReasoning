# AutomatedReasoning

**Everyone trusts someone. Does that mean there’s one person everyone trusts?**

Try it with Python 3.10 or newer from the repository root. The command uses only the standard library.

```sh
python3 backend/check.py \
  --axiom 'forall x exists y Trusts(x,y)' \
  --goal 'exists y forall x Trusts(x,y)'
```

The result is **COUNTEREXAMPLE**. In this two-person world, each person trusts only themselves. Every row has a true cell. Neither column has two.

| Trusts | Person 0 | Person 1 |
| :--- | :---: | :---: |
| Person 0 | True | False |
| Person 1 | False | True |

Swap the two formulas and the result is **PROVED**. If one person has everyone’s trust, that person supplies a witness for every row.

[Open the local workbench](#run-the-workbench) · [Check your own argument](#check-your-own-argument) · [Verify a result](#verify-a-counterexample) · [Trace a cycle](#nine-steps-home) · [Explore a lattice](#two-failures-in-125-triples) · [University benchmark](benchmarks/university) · [Harder problems](benchmarks/university/harder) · [Search limits](#search-and-limits)

![The workbench shows both quantifier orders and a checked interpretation of Trusts on two people.](docs/trust.png)

## Check your own argument

Give one `--axiom` per premise and one `--goal`. Omit the axioms to test a logical truth.

```sh
python3 backend/check.py --axiom 'P implies Q' --axiom 'Q' --goal 'P'
```

Here `P = False` and `Q = True` satisfy both assumptions. Observing the consequence alone doesn’t establish the cause. The same premises and goal can be entered in the workbench.

| Result | What you can conclude |
| :--- | :--- |
| Proved | Resolution derived a contradiction using the negated goal. This does not establish that the axioms are consistent. |
| Conflicting axioms | The proof reaches a contradiction using only the axioms. In classical logic any conclusion follows. Check the premises first. |
| Counterexample | Every axiom holds in a particular model where the goal is false. The goal might be true in other models. |
| Unknown | Neither search settled the question within its limits. |

## Try a university exercise

A person at a conference is both a host and a speaker. Someone is missing from the host list. Someone is missing from the speaker list. **Must someone be missing from both?**

Select **Examples → Two roles** or run this adaptation of [exercise invalid-08](benchmarks/university/holdout.json).

```sh
python3 backend/check.py \
  --axiom 'exists x (Host(x) and Speaker(x))' \
  --axiom 'exists x not Host(x)' \
  --axiom 'exists x not Speaker(x)' \
  --goal 'exists x (not Host(x) and not Speaker(x))'
```

| Person | Hosts | Speaks |
| :--- | :---: | :---: |
| 0 | Yes | Yes |
| 1 | No | Yes |
| 2 | Yes | No |

The two people missing from the lists can be different. With only two people, the person without one role would have to lack both. The old two-object search returned **Unknown**. The workbench now finds the three-person counterexample. Switch `Host(2)` to false. All three premises stay true and the conclusion turns true in this model.

## What changes when a sixth guest arrives?

Choose **Examples → Dinner for five**. Can five guests avoid having three mutual friends or three mutual strangers? Each true cell means one guest knows another. The friendships form a ring. No three guests form a triangle, and the same holds for the strangers.

1. Switch `Edge(0, 1)` to true. The symmetry axiom fails because the change only goes one way.
2. Switch `Edge(1, 0)` to true. All premises hold again. Guests 0, 1 and 4 now form a triangle, so the edited model no longer refutes the goal.

Choose **Try Dinner for six**. The goal stays the same. The last premise now requires six distinct guests. The result changes from a counterexample to a **215-step proof**.

![Dinner for six with the proof open and guests 0, 3 and 5 highlighted as mutual friends](docs/dinner.png)

Try to break the highlighted triangle by selecting an outer guest. A different trio always takes its place. The picture keeps the first five guests in a ring. The [proof](benchmarks/university/harder#how-the-dinner-proof-works) covers every arrangement, including groups larger than six.

Choose **Final step** and follow the two parent links to see which claims contradict each other. Choose **Save proof** to replay the derivation locally with just Python.

```sh
python3 backend/verify_ground.py < ground-proof.json
```

Expect `Verified ground proof.` The [checker](backend/verify_ground.py) rebuilds the input clauses with the same parser, clause converter and equality rules. It checks each substitution and resolution against earlier lines without running the search. As with a saved model, check that the included formulas are the ones you intended.

## Two failures in 125 triples

Choose **Examples → Lattice distributivity**. Do the usual rules for meet (∧) and join (∨) guarantee that meet distributes over join?

The prover builds two operation tables on five objects. **All nine premises hold.** Only two of the 125 ordered triples break the proposed law. For x = 0, y = 1 and z = 2, the two sides land on different points.

| Join first | Meet first |
| :--- | :--- |
| 0 ∧ (1 ∨ 2) = 0 ∧ 4 = **0** | (0 ∧ 1) ∨ (0 ∧ 2) = 3 ∨ 2 = **2** |

![The pentagon lattice with 0 and 2 highlighted and the operation tables showing the calculation](docs/lattice.png)

Change **z** to **1**. Now both sides agree. Select **Next failure** to jump to a triple where they differ. The numbers label objects, and the lines in the diagram define their order. **Save JSON** exports the formulas and complete tables for [verification](#verify-a-counterexample).

## Nine steps home

If nine applications of a function take you back to A, must three do the same?

Choose **Examples → Nine steps home**. Select **Hypothesis · 3 steps**, then **Axiom · 9 steps**. The marker visits eight other objects before returning to A. The row beneath the diagram shows the actual function in the counterexample.

![A nine-object cycle with step 3 selected and the corresponding function entry highlighted](docs/orbit.png)

Why nine objects? The first return time must divide nine. A return after one or three steps would make the hypothesis true. Choose **Check converse** to see the proof in the other direction.

## Benchmark results

| Benchmark | Result |
| :--- | :--- |
| [Calgary and Yale](benchmarks/university) | 96/96, with 45 proofs and 51 checked counterexamples |
| [Four-object and exact-cardinality probes](benchmarks/university#beyond-the-course-score) | 3/3 |
| [Harder problems](benchmarks/university/harder) | 70/70, including all 24 minimum-size checks, 30 Pelletier theorems and 16 course variants |
| [Eight matched pairs](benchmarks/university/harder/transfer.md) | 13/16 on first use of the new solver, 16/16 after follow-up |
| [Finite algebra](benchmarks/university/harder/algebra.md) | 6/13 on first use of table propagation, 13/13 with equality reasoning |
| [Schedules and buffers](benchmarks/university/harder/sweep.md) | 10/10 on first use, with minimum counterexamples of four through eight objects |
| [Equality controls](benchmarks/university/harder/identities.md) | 7/8 on first use, 8/8 after extending the search to nested terms |

All **216 benchmark rows** match their labels, with 101 proofs and 115 verified counterexamples. Cases share premises and some informed development. The [score history](benchmarks/university/harder) separates first attempts from later runs. The solver can still return **Unknown** on new problems.

## Verify a counterexample

Use **Save JSON** in the workbench or send the command’s certificate straight into the checker.

```sh
python3 backend/check.py --axiom 'P implies Q' --axiom 'Q' --goal 'P' --certificate \
  | python3 backend/verify_model.py
```

Expect `Verified counterexample.` To recheck a saved file, use `python3 backend/verify_model.py < counterexample.json`. The [checker](backend/verify_model.py) shares the grammar but evaluates the original formulas directly. It never calls resolution, clause conversion or model search. Compare the included formulas with the question you intended to ask.

The checker exits 0 only on success. The ordinary `check.py` command exits 0 for a completed decision, 1 for unknown and 2 for invalid input. With `--certificate`, only a verified counterexample produces output on stdout and exits 0. With `--ground-proof`, only a proof from the ground resolution strategy produces a JSON certificate and exits 0.

## Run the workbench

Use Python 3.10+ and Node.js 20.9+ with npm. From the repository root, start the Flask API in one terminal.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python backend/api.py
```

In a second terminal, start the Next.js app.

```sh
cd frontend
npm ci
npm run dev
```

Open [127.0.0.1:3000](http://127.0.0.1:3000). Next.js forwards `/api` calls to `http://127.0.0.1:5000`. If that port is busy, set `PORT=5050` for Flask and `PROVER_URL=http://127.0.0.1:5050` before starting or building Next.js.

The app starts with **Who trusts whom?** Change either false cell to true. One column now contains two true cells, so the hypothesis holds in this edited model. Reset the table or select **Check converse** to swap the single axiom and hypothesis and run the search again. Changing a table edits just that interpretation. Changing the formulas starts a new problem.

## Read a proof

Choose **Examples → Socrates**. Step 4 substitutes `Socrates` for `x` in the universal rule. It cancels `Human(Socrates)` against `¬Human(Socrates)`, leaving `Mortal(Socrates)`. Step 5 resolves that with the negated hypothesis to produce the empty clause `□`. Expand either step to visit its parents. **Trace** shows a text version.

Change the second axiom to `Human(Plato)` and press **Run proof** or **Ctrl/⌘ + Enter**. The result changes to **Counterexample**. Inspect which objects are human and which are mortal. The rule leaves Socrates’s mortality open once the assumption about him is removed.

<details>
<summary>See the resolution steps</summary>

![Socrates proof with the substitution and complementary literals expanded](docs/workbench.png)

</details>

### When two names refer to one person

Choose **Examples → Two names**. Ada signed the report. If Ada is the editor, did the editor sign it?

```sh
python3 backend/check.py --axiom 'Ada = Editor' --axiom 'Signed(Ada)' --goal 'Signed(Editor)'
```

Expand **Equality rule** to see why `Signed(Ada)` transfers to `Signed(Editor)`. Change the first axiom to `Ada != Editor` and run it again. The counterexample assigns the names to different people and only Ada signs.

### Why does the order of multiplication disappear?

Choose **Examples → Self-inverse products**. The assumptions say multiplication is associative, has an identity and satisfies `mul(x,x) = Unit` for every x. Reversing the two factors gives an inverse of their product. The product is also its own inverse, so the two orders agree.

Select **Final step** and follow its parents, or **Save proof** to replay the 87 steps with `python3 backend/verify_ground.py < ground-proof.json`. The [equality search](backend/equations.py) records how each pair of terms became equal. The checker requires ordinary substitutions and resolutions for every inference.

## Write formulas

- Use uppercase names for predicates and constants, as in `Knows(Ada, Bob)`. Use lowercase for variables and functions, as in `Knows(x, mentor(x))`. Keep the number of arguments to each predicate or function fixed.
- Write `forall x` or `∀x` and `exists x` or `∃x`. A quantifier extends to the end of its surrounding formula. Free variables are universally quantified **before** negating the hypothesis. For instance, `P(a)` means `forall a P(a)`. Use `P(A)` for a named individual.
- Use `=` for identity and `!=` or `≠` for distinct objects. For example, `mentor(Ada) = Ben`. Two names may refer to the same object unless the formulas rule that out.
- Operators in decreasing precedence are `not` (¬), `and` (∧), `or` (∨), `implies` (→) and `iff` (↔). Implication associates to the right. Use parentheses to group terms. Propositions such as `P`, `true` and `false` are supported.

## API

```sh
curl -s http://127.0.0.1:5000/api/prove \
  -H 'Content-Type: application/json' \
  -d '{"axioms":["forall x exists y Trusts(x,y)"],"hypothesis":"exists y forall x Trusts(x,y)","counterexamples":true}'
```

`POST /api/prove` accepts zero to 24 axioms and a hypothesis. By default it runs resolution alone for compatibility. The response includes `status` (`proved` or `unknown`), `reason`, `steps`, `trace` and search statistics. JSON parent and axiom indices start at zero. The UI and text trace number steps from one. Successful traces retain only ancestors of `□`. Unknown results include the search log. Invalid formulas return HTTP 400 with a field and, when available, a one-based character position.

Set `counterexamples: true` to enable the same model search as the workbench. A checked result has `status: "counterexample"`, a `resolution_reason` and a `counterexample` object containing `axioms`, `hypothesis` and `model`. Send that object to `POST /api/evaluate` to get a Boolean per axiom and one for the hypothesis. Invalid or over-budget interpretations return HTTP 400. The model uses zero-based object IDs and complete row-major tables with the last argument varying fastest. Equality compares object IDs directly. A counterexample found before resolution has `resolution_reason: "not_run"`, zero generated clauses and no proof steps.

On a `ground_resolution` proof, combine the `axioms` and `hypothesis` from `ground_proof` with the top-level `steps` to reproduce the saved certificate. An `instance` step substitutes a ground term for every variable of its single parent. A verified counterexample recovered from a ground assignment has `model_source: "ground_assignment"`.

`POST /api/parse` takes `{"statement":"P implies Q"}` and returns clauses in conjunctive normal form. `GET /api/examples` lists the examples. `GET /api/health` checks the server.

## Search and limits

The [parser](backend/logic_parser.py) standardizes bound variables and introduces fresh Skolem terms such as `$s1(x)`. The [engine](backend/inference_engine.py) applies resolution and factoring with an occurs check. Choose `unit_preference`, `size_weight`, `breadth_first`, `set_of_support` or `literal_selection`. Set of support begins with the negated hypothesis. Literal selection limits which literals can cancel to reduce branching. The default `hybrid` tries other strategies when a search budget runs out.

Proof steps marked `identity` use reflexivity, symmetry, transitivity or substitution in a predicate or function. For a goal `A iff B`, optionally preceded by universal quantifiers, the internal symbol `$case` selects the possibility that A holds and B fails. Its negation selects the reverse. A successful proof rules out both possibilities.

This educational prover has bounded search and no arithmetic. It can miss valid proofs. Each formula allows up to 2,048 characters and 256 tokens. Conversion limits clause expansion and term size. Each of the five selectable resolution strategies has a one-second search budget, a 384-clause cap and a configurable `max_iterations` from 1 to 1,000. A limit leaves the proof search undecided. Only a checked model can establish a counterexample.

Hybrid can also try [ground resolution](backend/ground_resolution.py). It substitutes specific terms into universal clauses and searches for a contradiction. This stage gets one second, up to `max_iterations` search nodes, 32 starting names and 20,000 instantiation attempts. A proof must pass replay within 8,192 steps. Satisfying the selected instances alone leaves the question open. With counterexamples enabled, an assignment can suggest a model, which must pass the original formula checks.

[Model search](backend/counterexample.py) tries domains of **one through ten objects**. For formulas with equality it runs before resolution. Otherwise it runs after an inconclusive proof attempt. Ground facts about a group of names are checked together so that a bad assignment can be rejected before introducing more names. The table limit is 128 entries including constants. The first search allows 256 pending assignments and 100,000 reads per size. If it runs out of work on a problem without constants or functions, a [second search](backend/relational.py) expands quantifiers over the domain and tries Boolean assignments, with limits of 50,000 formula visits and 100,000 clause visits per size.

On problems with functions, a failed first pass can trigger [table propagation](backend/table_search.py) at the same size. The solver narrows possible values for table entries and nested expressions, revisits affected equations and branches on remaining choices. It skips interchangeable object labels. A model found this way has `model_source: "table_propagation"`. When present, `table_attempts` lists the size, search nodes and outcome for each fallback attempt. Its limits per size are 100,000 expansion units, 200,000 dependency links, 256 internal cells, 400,000 propagation visits and 2,048 search nodes.

The [verifier](backend/verify_model.py) evaluates the original formulas in a separate budget of 100,000 steps. A checked model demonstrates that its size is sufficient. A smaller size may have exceeded a search limit. No finite search failure counts as a proof.

Try requiring four distinct objects. The following command prints a checked counterexample with one object per name. Choose **Examples → Four seats** to see those same four people in a directed cycle.

```sh
python3 backend/check.py --axiom 'A != B and A != C and A != D and B != C and B != D and C != D' --goal false
```

## Verify the project

With the virtual environment active, run these commands from the repository root. Stop any local prover first. The browser tests start their own servers.

```sh
python -m unittest discover -s backend -v
python backend/test_benchmarks.py
python benchmarks/university/run.py --all
python benchmarks/university/harder/check_orders.py
cd frontend
npm ci
npm run typecheck
npx playwright install chromium --no-shell
export PROVER_URL=http://127.0.0.1:4251
npm run build
npm test
```

The tests replay proof steps, compare 169 propositional entailments with truth tables and check that none of five resolution strategies proves any of 913 pairs with known two-element countermodels. Browser tests exercise the real API, keyboard editing, proof navigation, stale responses and mobile layouts.

The [end-to-end test](backend/test_counterexample.py) tries all 1,024 ordered pairs of 32 small formulas. It checks the returned models against [handwritten truth conditions](backend/test_countermodels.py), including the case where two constants name the same object. It requires a resolution proof for every remaining pair.

| Outcome | [Previous prover](https://github.com/Taz33m/AutomatedReasoning/tree/1c8f5db) | With model search |
| :--- | ---: | ---: |
| Checked counterexample | 0 | 918 |
| Resolution proof | 106 | 106 |
| Unknown | 918 | 0 |

Why five extra counterexamples? Consider `exists x P(x)` and the goal `P(A) or P(B)`. With two objects and two distinct names, the goal must hold. But both names can refer to the same object, leaving a second unnamed object where `P` holds. The original 913 cases assumed distinct names. This synthetic suite measures small formulas only.

## Contributing

For a wrong answer, [open an issue](https://github.com/Taz33m/AutomatedReasoning/issues) with the smallest shareable axioms and goal, the result you expected and a model or derivation that explains why. Saved files contain your formulas. Remove private examples before sharing. For a fix, add the failing case under `backend/` or `frontend/tests/` and run the checks above.

[MIT license for the code](LICENSE) · [Exercise credits and terms](benchmarks/university#sources)
