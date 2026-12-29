import Counterexample from './counterexample'
import { useState } from 'react'
import {
  ArrowUpRight,
  Check,
  ChevronDown,
  CircleCheck,
  CircleHelp,
  Copy,
  ListTree,
  SquareTerminal,
  TriangleAlert,
} from 'lucide-react'
import { type Proof, type Step, strategies } from './logic'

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
          <p>
            {isFactor ? 'Merge' : 'Cancel'} <code>{first}</code> and <code>{second}</code>.
          </p>
          {step.clause === '□' && <p>No literal remains. The empty clause is a contradiction.</p>}
        </>
      )}
    </div>
  )
}

function Derivation({ proof }: { proof: Proof }) {
  const { steps } = proof
  const [open, setOpen] = useState(() =>
    proof.status === 'proved'
      ? steps.findIndex((s) => s.operation === 'resolution' || s.operation === 'factoring')
      : -1,
  )
  function jump(n: number) {
    setOpen(n)
    requestAnimationFrame(() => document.getElementById(`step-${n}`)?.focus())
  }

  return (
    <ol
      className="derivation"
      aria-label={proof.status === 'proved' ? 'Proof steps' : 'Search steps'}
    >
      {steps.map((step, i) => (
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
      ))}
    </ol>
  )
}

export default function ProofPanel({ proof, hint }: { proof: Proof; hint?: string }) {
  const [text, setText] = useState(false)
  const [copy, setCopy] = useState<'Copy' | 'Copied' | 'Select text to copy'>('Copy')
  if (proof.counterexample) {
    return <Counterexample original={proof.counterexample} proof={proof} hint={hint} />
  }
  const conflict = proof.reason === 'inconsistent_axioms'
  const proved = proof.status === 'proved'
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
        <div className="actions">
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
      {text ? (
        <pre className="trace" tabIndex={0}>
          {proof.trace}
        </pre>
      ) : (
        <Derivation proof={proof} />
      )}
      <footer>
        <span>{strategies[proof.strategy][0]}</span>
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
            {proof.attempts.map((a) => strategies[a.strategy][0]).join(' → ')}
          </p>
        )}
      </footer>
    </>
  )
}
