import { useState } from 'react'
import { ArrowRight, ChevronDown } from 'lucide-react'
import type { Certificate, Problem } from './logic'

type Triple = [number, number, number]

export function readLattice(problem: Problem, certificate?: Certificate) {
  if (
    !certificate?.model ||
    certificate.hypothesis !== problem.hypothesis ||
    !Array.isArray(certificate.axioms) ||
    certificate.axioms.length !== problem.axioms.length ||
    !problem.axioms.every((a, i) => a === certificate.axioms[i])
  )
    return

  const { size, functions, constants, predicates } = certificate.model
  if (
    !Number.isInteger(size) ||
    size < 1 ||
    size > 8 ||
    !constants ||
    typeof constants !== 'object' ||
    Array.isArray(constants) ||
    Object.keys(constants).length ||
    !Array.isArray(predicates) ||
    predicates.length ||
    !Array.isArray(functions) ||
    functions.length !== 2
  )
    return

  const domain = Array.from({ length: size }, (_, i) => i)
  function operation(name: string) {
    const table = functions.find((f) => f?.name === name)
    if (
      table?.arity !== 2 ||
      !Array.isArray(table.values) ||
      table.values.length !== size ** 2 ||
      !table.values.every((n) => domain.includes(n))
    )
      return
    return (x: number, y: number) => table.values[x * size + y]
  }

  const meet = operation('meet')
  const join = operation('join')
  if (!meet || !join) return

  // Check the lattice laws before interpreting meet as an order. A failure of
  // distributivity also witnesses an incomparable pair (the last axiom).
  const failures: Triple[] = []
  for (const x of domain) {
    if (meet(x, x) !== x || join(x, x) !== x) return
    for (const y of domain) {
      if (meet(x, y) !== meet(y, x) || join(x, y) !== join(y, x)) return
      if (meet(x, join(x, y)) !== x || join(x, meet(x, y)) !== x) return
      for (const z of domain) {
        if (meet(x, meet(y, z)) !== meet(meet(x, y), z)) return
        if (join(x, join(y, z)) !== join(join(x, y), z)) return
        if (meet(x, join(y, z)) !== join(meet(x, y), meet(x, z))) failures.push([x, y, z])
      }
    }
  }
  if (!failures.length) return
  return { domain, meet, join, failures }
}

export type Lattice = NonNullable<ReturnType<typeof readLattice>>

function Diagram({ lattice, left, right }: { lattice: Lattice; left: number; right: number }) {
  const { domain, meet } = lattice
  const below = (a: number, b: number) => a !== b && meet(a, b) === a
  const covers = domain.map((a) =>
    domain.filter((b) => below(a, b) && !domain.some((c) => below(a, c) && below(c, b))),
  )
  // Give each maximal chain a column and center shared nodes over their columns.
  function chains(a: number): number[][] {
    if (!covers[a].length) return [[a]]
    return covers[a].flatMap(chains).map((tail) => [a, ...tail])
  }
  const paths = chains(domain.reduce(meet))
  const points = domain.map((n) => {
    const columns = paths.flatMap((path, i) => (path.includes(n) ? [i] : []))
    const column = columns.reduce((a, b) => a + b) / columns.length
    const above = domain.filter((m) => below(n, m)).length
    const under = domain.filter((m) => below(m, n)).length
    return {
      x: 24 + (152 * column) / (paths.length - 1),
      y: 24 + (152 * above) / (above + under),
    }
  })
  const edges = covers.flatMap((row, a) => row.map((b) => [a, b]))
  return (
    <svg
      className="hasse"
      viewBox="0 0 200 200"
      role="img"
      aria-label={'Hasse diagram. ' + edges.map(([a, b]) => `${b} covers ${a}`).join(', ')}
    >
      {edges.map(([a, b]) => (
        <line
          key={a + '-' + b}
          x1={points[a].x}
          y1={points[a].y}
          x2={points[b].x}
          y2={points[b].y}
        />
      ))}
      {points.map(({ x, y }, n) => (
        <g key={n} className={n === left ? 'lhs' : n === right ? 'rhs' : undefined}>
          <circle cx={x} cy={y} r="18" />
          <text x={x} y={y} dy=".35em" textAnchor="middle">
            {n}
          </text>
        </g>
      ))}
    </svg>
  )
}

type Pair = [number, number]

function OperationTable({
  lattice,
  op,
  left,
  right,
}: {
  lattice: Lattice
  op: 'meet' | 'join'
  left: Pair
  right: Pair[]
}) {
  const { domain } = lattice
  return (
    <div className="relation-scroll">
      <table className="relation" aria-label={op}>
        <thead>
          <tr>
            <th scope="col">{op}</th>
            {domain.map((b) => (
              <th key={b} scope="col">
                {b}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {domain.map((a) => (
            <tr key={a}>
              <th scope="row">{a}</th>
              {domain.map((b) => {
                const matches = ([x, y]: Pair) => a === x && b === y
                const first = matches(left)
                const second = right.some(matches)
                const side = first && second ? 'both' : first ? 'lhs' : second ? 'rhs' : undefined
                const value = lattice[op](a, b)
                return (
                  <td key={b} className={side} title={`${op}(${a}, ${b}) = ${value}`}>
                    {value}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function LatticeExplorer({ lattice }: { lattice: Lattice }) {
  const { domain, meet, join, failures } = lattice
  const [triple, setTriple] = useState(failures[0])
  const [x, y, z] = triple
  const yz = join(y, z)
  const xy = meet(x, y)
  const xz = meet(x, z)
  const left = meet(x, yz)
  const right = join(xy, xz)
  const agrees = left === right

  function nextFailure() {
    const current = failures.findIndex(([a, b, c]) => a === x && b === y && c === z)
    setTriple(failures[(current + 1) % failures.length])
  }

  return (
    <section className="lattice" aria-label="Lattice distributivity">
      <div className={agrees ? 'calculation agrees' : 'calculation'}>
        <Diagram lattice={lattice} left={left} right={right} />
        <div className="terms">
          <div className="variables">
            {['x', 'y', 'z'].map((variable, i) => (
              <label key={variable} className="select">
                <span>{variable}</span>
                <select
                  value={triple[i]}
                  onChange={(event) => {
                    const next: Triple = [...triple]
                    next[i] = Number(event.target.value)
                    setTriple(next)
                  }}
                >
                  {domain.map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
                <ChevronDown size={14} />
              </label>
            ))}
          </div>
          <div className="lhs">
            <strong>Left · Join first</strong>
            <code>
              {x} ∧ ({y} ∨ {z}) = {x} ∧ {yz} = {left}
            </code>
          </div>
          <div className="rhs">
            <strong>Right · Meet first</strong>
            <code>
              ({x} ∧ {y}) ∨ ({x} ∧ {z}) = {xy} ∨ {xz} = {right}
            </code>
          </div>
          <div className="field-heading">
            <output aria-live="polite">
              <span className="lhs">{left}</span> {agrees ? '=' : '≠'}{' '}
              <span className="rhs">{right}</span>
            </output>
            <button onClick={nextFailure}>
              Next failure <ArrowRight size={14} />
            </button>
          </div>
        </div>
        <p>
          Follow the lines up for join (∨), the lowest point at or above both inputs. Follow them
          down for meet (∧), the highest point at or below both.
        </p>
      </div>
      <div className="operations">
        <OperationTable
          lattice={lattice}
          op="meet"
          left={[x, yz]}
          right={[
            [x, y],
            [x, z],
          ]}
        />
        <OperationTable lattice={lattice} op="join" left={[y, z]} right={[[xy, xz]]} />
      </div>
    </section>
  )
}
