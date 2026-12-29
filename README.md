# Hybrid Theorem Prover

Explore classical first-order logic with a local resolution prover. Run one of [eight examples](examples.json), inspect the clauses behind each inference, or edit the problem and try a new proof.

![Socrates proof with the substitution and complementary literals expanded](docs/workbench.png)

## Run locally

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

## Read a proof

The app runs **Socrates** on load. Step 4 substitutes `Socrates` for `x` in the universal rule. It cancels `Human(Socrates)` against `¬Human(Socrates)`, leaving `Mortal(Socrates)`. Step 5 resolves that with the negated hypothesis to produce the empty clause `□`. Expand either step to visit its parents. **Trace** shows a text version.

Change the second axiom to `Human(Plato)` and press **Run proof** or **Ctrl/⌘ + Enter**. The result becomes **Unknown**. No contradiction was found, so the hypothesis remains undecided. **Conflicting axioms** means the displayed proof derives a contradiction without using the hypothesis. Any conclusion follows from inconsistent premises in classical logic. The engine does not separately establish consistency.

## Write formulas

- Use uppercase names for predicates and constants, as in `Knows(Ada, Bob)`. Use lowercase for variables and functions, as in `Knows(x, mentor(x))`. Keep the number of arguments to each predicate or function fixed.
- Write `forall x` or `∀x` and `exists x` or `∃x`. A quantifier extends to the end of its surrounding formula. Free variables are universally quantified **before** negating the hypothesis. For instance, `P(a)` means `forall a P(a)`. Use `P(A)` for a named individual.
- Operators in decreasing precedence are `not` (¬), `and` (∧), `or` (∨), `implies` (→) and `iff` (↔). Implication associates to the right. Use parentheses to group terms. Propositions such as `P`, `true` and `false` are supported.

## API

```sh
curl -s http://127.0.0.1:5000/api/prove \
  -H 'Content-Type: application/json' \
  -d '{"axioms":["forall x R(x,f(x))"],"hypothesis":"forall x exists y R(x,y)","strategy":"hybrid"}'
```

`POST /api/prove` accepts zero to 24 axioms and a hypothesis. The response includes `status` (`proved` or `unknown`), `reason`, `steps`, `trace` and search statistics. JSON parent and axiom indices start at zero. The UI and text trace number steps from one. Successful traces retain only ancestors of `□`. Unknown results include the search log. Invalid formulas return HTTP 400 with a field and, when available, a one-based character position.

`POST /api/parse` takes `{"statement":"P implies Q"}` and returns clauses in conjunctive normal form. `GET /api/examples` lists the examples. `GET /api/health` checks the server.

## Search and limits

The [parser](backend/logic_parser.py) standardizes bound variables and introduces fresh Skolem terms such as `$s1(x)`. The [engine](backend/inference_engine.py) applies resolution and factoring with an occurs check. Choose `unit_preference`, `size_weight`, `breadth_first` or `set_of_support`. The last prioritizes the negated hypothesis before falling back to unrestricted search. The default `hybrid` tries other strategies when a search budget runs out.

This is an educational, bounded prover without equality or arithmetic. It can miss valid proofs. Each formula allows up to 2,048 characters and 256 tokens. Conversion limits clause expansion and term size. Each strategy has a one-second search budget, a 384-clause cap and a configurable `max_iterations` from 1 to 1,000. A limit yields **Unknown**, never a disproof.

## Verify

With the virtual environment active, run these commands from the repository root. Stop any local prover first. The browser tests start their own servers.

```sh
python -m unittest discover -s backend -v
python backend/test_benchmarks.py
cd frontend
npm ci
npm run typecheck
npx playwright install chromium --no-shell
export PROVER_URL=http://127.0.0.1:4251
npm run build
npm test
```

The tests replay proof steps, compare 169 propositional entailments with truth tables and check 913 premise–goal pairs with known two-element countermodels across all four strategies. Browser tests exercise the real API, keyboard editing, proof navigation, stale responses and mobile layouts.

[MIT license](LICENSE)
