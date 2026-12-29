import Counterexample from './counterexample'
import { type ReactNode, useState } from 'react'
import {
  ArrowDownRight,
  ArrowUpRight,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleCheck,
  CircleHelp,
  Copy,
  Download,
  ListTree,
  SquareTerminal,
  TriangleAlert,
} from 'lucide-react'
import { type Problem, type Proof, type Step, methodName, saveJSON } from './logic'
import { readLattice } from './lattice'
import { readOrbit } from './orbit'

function bindings(map: Record<string, string>) {
  return Object.entries(map)
    .map(([name, term]) => `${name} ↦ ${term}`)
    .join(', ')
}

function stepLabel(step: Step) {
  switch (step.operation) {
    case 'axiom':
      return `Axiom ${step.axiom_index! + 1}`
    case 'identity':
      return 'Equality rule'
    case 'negated_goal':
      return 'Negated hypothesis'
    case 'resolution':
      return `Resolve ${step.parent1! + 1}, ${step.parent2! + 1}`
    case 'factoring':
      return `Factor ${step.parent1! + 1}`
    case 'instance':
      return `Instantiate ${step.parent1! + 1}`
  }
}

function Details({ step, steps, jump }: { step: Step; steps: Step[]; jump: (n: number) => void }) {
  const isFactor = step.operation === 'factoring'
  const [first, second] = isFactor ? step.pivots : step.resolved_pivots
  const renaming = bindings(step.renaming)
  const substitution = bindings(step.substitutions)
  const parents = [step.parent1, step.parent2].filter((n) => n !== null)
  return (
    <div className="step-details">
      {step.source ? (
        <>
          <p>
            {step.operation === 'identity'
              ? 'Built-in equality rule'
              : step.operation === 'axiom'
                ? 'Source axiom'
                : 'Hypothesis before negation'}
          </p>
          <code>{step.source}</code>
          {step.clause.includes('$case') && (
            <p>
              To refute an equivalence, one side must be true and the other false. $case selects the
              left side as true. Its negation selects the right.
            </p>
          )}
          {step.clause.includes('$s') && <p>Each $s symbol names a fresh Skolem term.</p>}
        </>
      ) : (
        <>
          <div className="parents">
            {parents.map((n, i) => (
              <button key={i} onClick={() => jump(n)} title={steps[n].clause}>
                Step {n + 1} <ArrowUpRight size={13} />
              </button>
            ))}
          </div>
          {step.operation === 'instance' && (
            <p>The parent holds for every choice of its variables. Apply it to these terms.</p>
          )}
          {renaming && (
            <p>
              Rename in the second parent <code>{renaming}</code>
            </p>
          )}
          {substitution && (
            <p>
              Substitute <code>{substitution}</code>
            </p>
          )}
          {step.operation !== 'instance' && (
            <p>
              {isFactor ? 'Merge' : 'Cancel'} <code>{first}</code> and <code>{second}</code>.
            </p>
          )}
          {step.clause === '□' && <p>No literal remains. The empty clause is a contradiction.</p>}
        </>
      )}
    </div>
  )
}

const pageSize = 24

function Derivation({ proof }: { proof: Proof }) {
  const { steps } = proof
  const [start, setStart] = useState(0)
  const pages = Math.ceil(steps.length / pageSize)
  const [open, setOpen] = useState(() =>
    proof.status === 'proved'
      ? steps.findIndex((s) => ['instance', 'resolution', 'factoring'].includes(s.operation))
      : -1,
  )
  function jump(n: number) {
    setStart(Math.floor(n / pageSize) * pageSize)
    setOpen(n)
    requestAnimationFrame(() => document.getElementById(`step-${n}`)?.focus())
  }

  return (
    <>
      {pages > 1 && (
        <div className="proof-pages">
          <div className="actions">
            <h3>
              {proof.status === 'proved' ? 'Proof' : 'Search'} · {steps.length} steps
            </h3>
            <button className="quiet" onClick={() => jump(steps.length - 1)}>
              Final step <ArrowDownRight size={14} />
            </button>
          </div>
          <div className="actions">
            <button
              className="icon"
              aria-label="Previous steps"
              disabled={!start}
              onClick={() => setStart(start - pageSize)}
            >
              <ChevronLeft />
            </button>
            <div className="select">
              <select
                aria-label="Step range"
                value={start}
                onChange={(event) => setStart(Number(event.target.value))}
              >
                {Array.from({ length: pages }, (_, page) => {
                  const first = page * pageSize
                  return (
                    <option key={first} value={first}>
                      {first + 1}–{Math.min(first + pageSize, steps.length)}
                    </option>
                  )
                })}
              </select>
              <ChevronDown size={14} />
            </div>
            <button
              className="icon"
              aria-label="Next steps"
              disabled={start + pageSize >= steps.length}
              onClick={() => setStart(start + pageSize)}
            >
              <ChevronRight />
            </button>
          </div>
        </div>
      )}
      <ol
        key={start}
        start={start + 1}
        className={pages > 1 ? 'derivation paged' : 'derivation'}
        aria-label={proof.status === 'proved' ? 'Proof steps' : 'Search steps'}
      >
        {steps.slice(start, start + pageSize).map((step, offset) => {
          const i = start + offset
          return (
            <li key={i} className={step.clause === '□' ? 'empty-clause' : undefined}>
              <button
                className="step"
                aria-expanded={open === i}
                id={`step-${i}`}
                onClick={() => setOpen(i === open ? -1 : i)}
              >
                <span className="number">{i + 1}</span>
                <code>
                  {step.clause}
                  {step.clause === '□' && <span>Empty clause</span>}
                </code>
                <span className="step-label">{stepLabel(step)}</span>
                <ChevronDown size={15} />
              </button>
              {open === i && <Details steps={steps} step={step} jump={jump} />}
            </li>
          )
        })}
      </ol>
    </>
  )
}

export default function ProofPanel({
  proof,
  example,
  children,
}: {
  proof: Proof
  example: (Problem & { hint?: string; illustration?: string }) | null
  children?: ReactNode
}) {
  const [text, setText] = useState(false)
  const [copy, setCopy] = useState<'Copy' | 'Copied' | 'Select text to copy'>('Copy')
  if (proof.counterexample || proof.status === 'counterexample') {
    const lattice =
      example?.illustration === 'lattice' ? readLattice(example, proof.counterexample) : undefined
    const orbit =
      example?.illustration === 'orbit' ? readOrbit(example, proof.counterexample) : undefined
    if (
      !proof.counterexample ||
      proof.status !== 'counterexample' ||
      (example?.illustration === 'lattice' && !lattice) ||
      (example?.illustration === 'orbit' && !orbit)
    ) {
      return (
        <div className="placeholder" role="alert">
          <h3>Couldn’t verify this model</h3>
          <p>Run the search again to check the current formulas.</p>
        </div>
      )
    }
    return (
      <Counterexample
        original={proof.counterexample}
        proof={proof}
        hint={example?.hint}
        lattice={lattice}
        orbit={orbit}
      />
    )
  }
  const conflict = proof.reason === 'inconsistent_axioms'
  const proved = proof.status === 'proved'
  const certificate = proved && proof.strategy === 'ground_resolution' && proof.ground_proof
  const Status = conflict ? TriangleAlert : proved ? CircleCheck : CircleHelp
  const stats = proof.statistics
  async function copyTrace() {
    try {
      await navigator.clipboard.writeText(proof.trace)
      setCopy('Copied')
      setTimeout(() => setCopy('Copy'), 2000)
    } catch {
      setText(true)
      setCopy('Select text to copy')
    }
  }
  return (
    <>
      <div className="panel-header">
        <h2>
          <ListTree size={18} />
          {proved ? 'Proof' : 'Search'}
        </h2>
        <div className={certificate ? 'actions proof-actions' : 'actions'}>
          {certificate && (
            <button
              className="quiet"
              onClick={() => saveJSON({ ...certificate, steps: proof.steps }, 'ground-proof.json')}
            >
              <Download size={15} /> Save proof
            </button>
          )}
          <button className="quiet" onClick={() => setText(!text)} aria-pressed={text}>
            {text ? <ListTree size={15} /> : <SquareTerminal size={15} />}
            {text ? 'Steps' : 'Trace'}
          </button>
          <button className="quiet" onClick={copyTrace} aria-label="Copy trace">
            {copy === 'Copied' ? <Check size={15} /> : <Copy size={15} />}
            <span aria-live="polite">{copy}</span>
          </button>
        </div>
      </div>
      <div className="verdict" role="status">
        <h3 className={proved && !conflict ? 'proved' : undefined}>
          <Status size={21} />
          {conflict ? 'Conflicting axioms' : proved ? 'Proved' : 'Unknown'}
        </h3>
        <p>{proof.message}</p>
      </div>
      {proved && !conflict && children}
      {text ? (
        <pre className="trace" tabIndex={0}>
          {proof.trace}
        </pre>
      ) : (
        <Derivation proof={proof} />
      )}
      <footer>
        <span>{methodName(proof.strategy)}</span>
        <span>
          {stats.iterations} {stats.iterations === 1 ? 'iteration' : 'iterations'}
        </span>
        <span>
          {stats.clauses_generated} {stats.clauses_generated === 1 ? 'clause' : 'clauses'} generated
        </span>
        <span>Max width {stats.max_clause_size}</span>
        {proof.attempts && proof.attempts.length > 1 && (
          <p>
            Strategies tried in order ·{' '}
            {proof.attempts.map((a) => methodName(a.strategy)).join(' → ')}
          </p>
        )}
      </footer>
    </>
  )
}
