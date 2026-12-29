import { useState } from 'react'
import { ArrowLeft, ArrowRight } from 'lucide-react'
import { functionModel, type Certificate, type Problem, type Table } from './logic'

export function readOrbit(problem: Problem, certificate?: Certificate) {
  const model = functionModel(problem, certificate)
  if (!model || Object.keys(model.constants).length !== 1 || model.functions.length !== 1) return
  const { A } = model.constants
  const [next] = model.functions
  const inDomain = (n: number) => Number.isInteger(n) && n >= 0 && n < model.size
  if (
    !inDomain(A) ||
    next?.name !== 'next' ||
    next.arity !== 1 ||
    !Array.isArray(next.values) ||
    next.values.length !== model.size ||
    !next.values.every(inDomain)
  )
    return

  // Object labels need not follow the order in which the function visits them.
  const path = [A]
  for (let i = 0; i < 9; i++) path.push(next.values[path[i]])
  if (path[9] !== A || path[3] === A) return
  return { next, path }
}

export type Orbit = NonNullable<ReturnType<typeof readOrbit>>

export function UnaryTable({ table, input }: { table: Table<number>; input?: number }) {
  return (
    <div className="relation-scroll">
      <table
        className="relation unary"
        aria-label={table.name}
        style={{ minWidth: 76 + 19 * table.values.length }}
      >
        <thead>
          <tr>
            <th scope="col">x</th>
            {table.values.map((_, x) => (
              <th scope="col" key={x} className={x === input ? 'active' : undefined}>
                {x}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">
              <code>{table.name}(x)</code>
            </th>
            {table.values.map((value, x) => (
              <td key={x} className={x === input ? 'active' : undefined}>
                {value}
              </td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  )
}

export default function OrbitExplorer({ orbit }: { orbit: Orbit }) {
  const { next, path } = orbit
  const [step, setStep] = useState(3)
  const input = path[step - 1]
  return (
    <section className="orbit" aria-label="Orbit of A">
      <div className="calculation">
        <div className="cycle">
          <svg viewBox="0 0 232 226" role="img" aria-label={`Orbit from A. ${path.join(' → ')}`}>
            {path.slice(0, 9).map((value, i) => {
              const angle = (2 * Math.PI * i) / 9
              const x = 116 + 92 * Math.sin(angle)
              const y = 116 - 92 * Math.cos(angle)
              return (
                <g key={value} transform={`translate(${x} ${y})`}>
                  <path
                    transform={`rotate(${40 * i + 20})`}
                    d="M21 0h21m-5 -5 5 5 -5 5"
                    className={i < step ? 'visited' : undefined}
                  />
                  <circle
                    r="17"
                    className={i === 0 ? 'home' : i === step ? 'current' : undefined}
                  />
                  <text textAnchor="middle" dy=".35em">
                    {value}
                  </text>
                </g>
              )
            })}
          </svg>
          <output aria-live="polite">
            {step ? `next(${input}) = ${path[step]}` : `A = ${path[0]}`}
          </output>
        </div>
        <div className="walk">
          <div className="field-heading">
            <button aria-label="Previous step" disabled={!step} onClick={() => setStep(step - 1)}>
              <ArrowLeft size={16} />
            </button>
            <strong>Step {step} of 9</strong>
            <button aria-label="Next step" disabled={step === 9} onClick={() => setStep(step + 1)}>
              <ArrowRight size={16} />
            </button>
          </div>
          {[3, 9].map((n) => (
            <button className="jump" key={n} aria-pressed={step === n} onClick={() => setStep(n)}>
              <span>
                {n === 3 ? 'Hypothesis' : 'Axiom'} · {n} steps
              </span>
              <code>
                {path[n]} {path[n] === path[0] ? '=' : '≠'} A
              </code>
            </button>
          ))}
        </div>
      </div>
      <UnaryTable table={next} input={input} />
    </section>
  )
}
