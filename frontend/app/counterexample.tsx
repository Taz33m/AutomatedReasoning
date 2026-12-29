import { useState } from 'react'
import { CircleCheck, Download, Grid2X2, RotateCcw, SquarePen } from 'lucide-react'
import { type Certificate, type Proof, type Table, saveJSON } from './logic'
import LatticeExplorer, { type Lattice } from './lattice'
import OrbitExplorer, { type Orbit, UnaryTable } from './orbit'

type Evaluation = { axioms: boolean[]; hypothesis: boolean }

function argumentsAt(index: number, size: number, arity: number) {
  if (!arity) return ''
  const args = Array<number>(arity)
  for (let i = arity - 1; i >= 0; i--) {
    args[i] = index % size
    index = Math.floor(index / size)
  }
  return '(' + args.join(', ') + ')'
}

function Relation({
  table,
  size,
  disabled,
  flip,
}: {
  table: Table<boolean>
  size: number
  disabled: boolean
  flip: (index: number) => void
}) {
  const domain = Array.from({ length: size }, (_, i) => i)
  function cell(i: number) {
    const name = table.name + argumentsAt(i, size, table.arity)
    return (
      <button
        aria-label={name}
        title={name}
        disabled={disabled}
        aria-pressed={table.values[i]}
        onClick={() => flip(i)}
      >
        {table.values[i] ? 'True' : 'False'}
      </button>
    )
  }
  if (table.arity === 2) {
    return (
      <div className="relation-scroll">
        <table
          className="relation"
          aria-label={table.name}
          style={{ minWidth: `calc(${size + 1} * var(--column-width))` }}
        >
          <thead>
            <tr>
              <th scope="col">
                <code>
                  {table.name}
                  <wbr />
                  <span>(x, y)</span>
                </code>
              </th>
              {domain.map((y) => (
                <th key={y} scope="col">
                  y = {y}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {domain.map((x) => (
              <tr key={x}>
                <th scope="row">x = {x}</th>
                {domain.map((y) => (
                  <td key={y}>{cell(x * size + y)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )
  }
  return table.values.map((_, i) => (
    <div className="fact" key={i}>
      <code>
        {table.name}
        {argumentsAt(i, size, table.arity)}
      </code>
      {cell(i)}
    </div>
  ))
}

function initialValues(input: Certificate) {
  return { axioms: input.axioms.map(() => true), hypothesis: false }
}

export default function Counterexample({
  original,
  proof,
  hint,
  lattice,
  orbit,
}: {
  original: Certificate
  proof: Proof
  hint?: string
  lattice?: Lattice
  orbit?: Orbit
}) {
  const [current, setCurrent] = useState(original)
  const [values, setValues] = useState<Evaluation>(() => initialValues(original))
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(false)
  const { model, axioms, hypothesis } = current
  const changed = current !== original
  const broken = values.axioms.findIndex((v) => !v)
  const valid = broken < 0 && !values.hypothesis
  const description = lattice
    ? `All ${axioms.length} axioms hold. Distributivity fails for ${lattice.failures.length} of ${model.size ** 3} triples.`
    : (!changed && hint) || proof.message

  async function flip(table: number, index: number) {
    const next = structuredClone(current)
    const bits = next.model.predicates[table].values
    bits[index] = !bits[index]
    setPending(true)
    setError(false)
    try {
      const response = await fetch('/api/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(next),
        signal: AbortSignal.timeout(5000),
      })
      if (!response.ok) throw new Error()
      const result = await response.json()
      setCurrent(next)
      setValues(result)
    } catch {
      setError(true)
    } finally {
      setPending(false)
    }
  }

  function reset() {
    setCurrent(original)
    setValues(initialValues(original))
    setError(false)
  }

  return (
    <>
      <div className="panel-header">
        <h2>
          <Grid2X2 size={18} /> Model
        </h2>
        <div className="actions">
          {changed && (
            <button className="quiet" onClick={reset} disabled={pending}>
              <RotateCcw size={15} /> Reset
            </button>
          )}
          {valid && (
            <button
              className="quiet"
              onClick={() => saveJSON(current, 'counterexample.json')}
              disabled={pending}
            >
              <Download size={15} /> Save JSON
            </button>
          )}
        </div>
      </div>
      <div className="verdict" role="status">
        <h3 className={valid ? 'proved' : undefined}>
          {valid ? <CircleCheck size={21} /> : <SquarePen size={21} />}
          {valid ? 'Counterexample' : 'Edited model'}
        </h3>
        <p>
          {valid
            ? description
            : broken >= 0
              ? `Axiom ${broken + 1} is false here. This model no longer satisfies the premises.`
              : 'The hypothesis holds in this model. A single example cannot prove it follows.'}
        </p>
      </div>
      <div className="model-body" aria-busy={pending}>
        <div className="domain">
          <strong>Domain</strong>
          <code>{'{' + Array.from({ length: model.size }, (_, i) => i).join(', ') + '}'}</code>
          <div className="constants">
            {Object.entries(model.constants).map(([name, id]) => (
              <code key={name}>
                {name} = {id}
              </code>
            ))}
          </div>
        </div>
        {lattice ? (
          <LatticeExplorer lattice={lattice} />
        ) : orbit ? (
          <OrbitExplorer orbit={orbit} />
        ) : (
          model.functions.map((f) =>
            f.arity === 1 ? (
              <UnaryTable key={f.name} table={f} />
            ) : (
              f.values.map((v, i) => (
                <code key={f.name + ':' + i}>
                  {f.name}
                  {argumentsAt(i, model.size, f.arity)} = {v}
                </code>
              ))
            ),
          )
        )}
        {model.predicates.map((table, t) => (
          <Relation
            key={table.name}
            table={table}
            size={model.size}
            disabled={pending}
            flip={(i) => flip(t, i)}
          />
        ))}
        {model.predicates.length > 0 && (
          <p className="model-hint">Select a truth value to change it and recheck the formulas.</p>
        )}
        {error && (
          <p role="alert">Couldn’t check that change. The previous model is still shown.</p>
        )}
        <div className="checks" aria-live="polite">
          {[...axioms, hypothesis].map((formula, i) => {
            const goal = i === axioms.length
            const holds = goal ? values.hypothesis : values.axioms[i]
            return (
              <div key={i}>
                <span>{goal ? 'Hypothesis' : 'Axiom ' + (i + 1)}</span>
                <code>{formula}</code>
                <strong>{holds ? 'True' : 'False'}</strong>
              </div>
            )
          })}
        </div>
      </div>
      <details className="model-log">
        <summary>
          Original search ·{' '}
          {proof.statistics.clauses_generated === 0
            ? 'Model found before resolution'
            : proof.statistics.clauses_generated + ' clauses generated'}
        </summary>
        <pre className="trace">{proof.trace}</pre>
      </details>
    </>
  )
}
