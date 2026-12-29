'use client'

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import {
  ArrowRight,
  ArrowUpDown,
  BookOpen,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  FilePenLine,
  Library,
  ListTree,
  LoaderCircle,
  Play,
  Plus,
  X,
} from 'lucide-react'
import {
  type Problem,
  type ProblemError,
  type Proof,
  type Strategy,
  operators,
  strategies,
} from './logic'
import ProofPanel from './proof'
import Dinner from './dinner'
import examples from '../../examples.json'

type Field = 'hypothesis' | `axioms.${number}`
type State =
  | { mode: 'initial' | 'idle' | 'searching' | 'unavailable' }
  | { mode: 'invalid'; failure: ProblemError }
  | { mode: 'done'; proof: Proof }

const blank = { axioms: [''], hypothesis: '' }
const fieldElement = (field: string) => document.getElementById(field) as HTMLTextAreaElement | null

function Guide() {
  const dialog = useRef<HTMLDialogElement>(null)
  return (
    <>
      <button className="quiet guide" onClick={() => dialog.current?.showModal()}>
        <BookOpen size={16} /> Syntax<span> guide</span>
      </button>
      <dialog ref={dialog} aria-labelledby="guide-title">
        <div className="panel-header">
          <h2 id="guide-title">Syntax guide</h2>
          <button
            className="icon"
            aria-label="Close syntax guide"
            onClick={() => dialog.current?.close()}
          >
            <X />
          </button>
        </div>
        <div className="guide-content">
          <p>
            Start predicates and constants with a capital letter. Use lowercase for variables and
            functions.
          </p>
          <code>forall x (Human(x) implies Mortal(x))</code>
          <code>Knows(Ada, mentor(Ada))</code>
          <table>
            <tbody>
              {operators.map(([symbol, keyword, label]) => (
                <tr key={symbol}>
                  <td>{symbol}</td>
                  <td>
                    <code>{keyword}</code>
                  </td>
                  <td>{label}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            Free variables mean “for all” in each formula. To prove that someone exists, write{' '}
            <code>exists x Human(x)</code>.
          </p>
          <p>
            Quantifiers extend to the end of the surrounding formula. From highest to lowest
            precedence, use ¬, ∧, ∨, →, ↔. Group with parentheses.
          </p>
          <p>
            Write <code>A = B</code> when two terms name the same object. Use <code>A != B</code> or{' '}
            <code>A ≠ B</code> for distinct objects. Different names alone do not imply different
            objects.
          </p>
          <p>
            Counterexamples use up to eight objects. An Unknown result leaves the question open.
            Arithmetic is unsupported.
          </p>
        </div>
      </dialog>
    </>
  )
}

export default function Home() {
  const [example, setExample] = useState<number | null>(0)
  const [problem, setProblem] = useState<Problem>(examples[0])
  const [strategy, setStrategy] = useState<Strategy>('hybrid')
  const [state, setState] = useState<State>({ mode: 'initial' })
  const active = useRef<Field>('axioms.0')
  const pendingFocus = useRef<{ field: Field; caret?: number } | null>(null)
  const request = useRef<AbortController | null>(null)
  const library = useRef<HTMLDialogElement>(null)
  const output = useRef<HTMLElement>(null)
  const current = example === null ? null : examples[example]
  const comparison = examples.findIndex((item) => item.name === current?.compare)
  const waiting = state.mode === 'initial' || state.mode === 'searching'
  const failure = state.mode === 'invalid' ? state.failure : null

  // Restore the caret as the controlled textarea updates. Waiting for a frame
  // can move it backwards after the next keystroke has already arrived.
  useLayoutEffect(() => {
    if (!pendingFocus.current) return
    const { field, caret } = pendingFocus.current
    pendingFocus.current = null
    const target = fieldElement(field)
    target?.focus()
    if (caret !== undefined) target?.setSelectionRange(caret, caret)
  }, [problem])

  const run = useCallback(async (input: Problem, method: Strategy, scroll = false) => {
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setState({ mode: 'searching' })
    try {
      const response = await fetch('/api/prove', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          axioms: input.axioms,
          hypothesis: input.hypothesis,
          strategy: method,
          counterexamples: true,
        }),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
      })
      const data = await response.json()
      if (controller.signal.aborted) return
      if (!response.ok && data.status === 'invalid') {
        setState({ mode: 'invalid', failure: data })
        const field = fieldElement(data.field)
        field?.focus()
        if (data.column) field?.setSelectionRange(data.column - 1, data.column)
        return
      }
      if (!response.ok) throw new Error()
      setState({ mode: 'done', proof: data })
      if (scroll && window.innerWidth < 900) {
        requestAnimationFrame(() => output.current?.scrollIntoView({ block: 'start' }))
      }
    } catch {
      if (!controller.signal.aborted) setState({ mode: 'unavailable' })
    }
  }, [])

  useEffect(() => {
    void run(examples[0], 'hybrid')
    return () => request.current?.abort()
  }, [run])

  function choose(index: number) {
    const n = (index + examples.length) % examples.length
    library.current?.close()
    setExample(n)
    setProblem(examples[n])
    active.current = 'axioms.0'
    void run(examples[n], strategy, examples[n].illustration === 'lattice')
  }

  function converse() {
    const swapped = { axioms: [problem.hypothesis], hypothesis: problem.axioms[0] }
    setProblem(swapped)
    const index = examples.findIndex(
      (x) =>
        x.axioms.length === 1 &&
        x.axioms[0] === swapped.axioms[0] &&
        x.hypothesis === swapped.hypothesis,
    )
    setExample(index < 0 ? null : index)
    active.current = 'axioms.0'
    void run(swapped, strategy, true)
  }

  function invalidate() {
    request.current?.abort()
    setState({ mode: 'idle' })
  }

  function edit(input: Problem, focus?: Field) {
    invalidate()
    setExample(null)
    setProblem(input)
    if (focus) pendingFocus.current = { field: focus }
  }

  function change(field: Field, value: string) {
    if (field === 'hypothesis') edit({ ...problem, hypothesis: value })
    else
      edit({
        ...problem,
        axioms: problem.axioms.map((a, i) => (field === `axioms.${i}` ? value : a)),
      })
  }

  function insert(symbol: string) {
    const field = active.current
    const target = fieldElement(field)
    if (!target) return
    const { selectionStart: start, selectionEnd: end, value } = target
    const token = ['∀', '∃', '¬'].includes(symbol) ? symbol : ` ${symbol} `
    pendingFocus.current = { field, caret: start + token.length }
    change(field, value.slice(0, start) + token + value.slice(end))
  }

  function row(value: string, index?: number) {
    const field: Field = index === undefined ? 'hypothesis' : `axioms.${index}`
    const invalid = failure?.field === field
    const label = index === undefined ? 'Hypothesis' : `Axiom ${index + 1}`
    return (
      <div key={field}>
        <div className={`formula ${invalid ? 'invalid' : ''}`}>
          <span aria-hidden>{index === undefined ? '⊢' : index + 1}</span>
          <textarea
            rows={1}
            aria-label={label}
            aria-invalid={invalid}
            aria-describedby={invalid ? 'field-error' : undefined}
            id={field}
            value={value}
            spellCheck={false}
            autoCapitalize="off"
            autoCorrect="off"
            onFocus={() => {
              active.current = field
            }}
            onChange={(e) => change(field, e.target.value)}
            placeholder={index === undefined ? 'Mortal(Socrates)' : 'Enter an axiom'}
          />
          {index !== undefined && (
            <button
              className="icon"
              aria-label={`Remove axiom ${index + 1}`}
              onClick={() => {
                const axioms = problem.axioms.filter((_, i) => i !== index)
                edit(
                  { ...problem, axioms },
                  axioms.length ? `axioms.${Math.min(index, axioms.length - 1)}` : 'hypothesis',
                )
              }}
            >
              <X size={15} />
            </button>
          )}
        </div>
        {invalid && (
          <p className="field-error" role="alert" id="field-error">
            {failure?.column && `Character ${failure.column} · `}
            {failure?.error}
          </p>
        )}
      </div>
    )
  }

  const canRun = !waiting && problem.hypothesis.trim().length > 0
  return (
    <>
      <header>
        <div className="container nav">
          <div className="brand">
            <span aria-hidden>⊢</span>Hybrid Theorem Prover
          </div>
          <div className="actions">
            <Guide />
            <button className="outline" onClick={() => edit(blank, 'axioms.0')}>
              <Plus size={16} /> New<span> problem</span>
            </button>
          </div>
        </div>
      </header>

      <main className="container">
        <div className="title-row">
          <div>
            <h1>{current?.name ?? 'Custom problem'}</h1>
            <p>
              {current?.description ?? 'Enter axioms and a hypothesis in first-order logic.'}
              {comparison >= 0 && (
                <button className="compare" onClick={() => choose(comparison)}>
                  Try {examples[comparison].name} <ArrowRight size={14} />
                </button>
              )}
            </p>
          </div>
          <div className="actions">
            <button className="outline" onClick={() => library.current?.showModal()}>
              <Library size={16} /> Examples
            </button>
            {current && (
              <div className="pager">
                <button
                  className="icon"
                  aria-label="Previous example"
                  onClick={() => choose(example! - 1)}
                >
                  <ChevronLeft />
                </button>
                <button
                  className="icon"
                  aria-label="Next example"
                  onClick={() => choose(example! + 1)}
                >
                  <ChevronRight />
                </button>
              </div>
            )}
          </div>
        </div>
        <dialog aria-labelledby="examples-title" ref={library}>
          <div className="panel-header">
            <h2 id="examples-title">Examples</h2>
            <button
              className="icon"
              aria-label="Close examples"
              onClick={() => library.current?.close()}
            >
              <X />
            </button>
          </div>
          <div className="examples">
            {examples.map((item, i) => (
              <button key={item.name} onClick={() => choose(i)}>
                <span>
                  {item.name}
                  <small>{item.description}</small>
                </span>
                {i === example ? <Check size={16} /> : <ArrowRight size={16} />}
              </button>
            ))}
          </div>
        </dialog>

        <div className="workspace">
          <section
            className="panel editor"
            onKeyDown={(e) => {
              if (canRun && e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
                e.preventDefault()
                void run(problem, strategy, true)
              }
            }}
          >
            <div className="panel-header">
              <h2>
                <FilePenLine size={18} /> Problem
              </h2>
              <div className="operators" role="group" aria-label="Insert operator">
                {operators.map(([symbol, keyword]) => (
                  <button
                    key={symbol}
                    aria-label={`Insert ${keyword}`}
                    title={keyword}
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => insert(symbol)}
                  >
                    {symbol}
                  </button>
                ))}
              </div>
            </div>
            <div className="inputs">
              <div className="field-group">
                <div className="field-heading">
                  <h3>Axioms</h3>
                  <button
                    className="quiet"
                    disabled={problem.axioms.length >= 24}
                    onClick={() =>
                      edit(
                        { ...problem, axioms: [...problem.axioms, ''] },
                        `axioms.${problem.axioms.length}`,
                      )
                    }
                  >
                    <Plus size={14} /> Add axiom
                  </button>
                </div>
                {problem.axioms.map((value, index) => row(value, index))}
                {!problem.axioms.length && <p>No axioms. Only logical truths can be proved.</p>}
              </div>
              <div className="field-group">
                <div className="field-heading">
                  <label htmlFor="hypothesis">Hypothesis</label>
                  {problem.axioms.length === 1 && (
                    <button
                      className="quiet"
                      disabled={!canRun || !problem.axioms[0].trim()}
                      onClick={converse}
                      title="Swap the axiom and hypothesis and run again"
                    >
                      <ArrowUpDown size={14} /> Check converse
                    </button>
                  )}
                </div>
                {row(problem.hypothesis)}
              </div>
              <div className="field-group">
                <label htmlFor="strategy">Search strategy</label>
                <div className="select">
                  <select
                    id="strategy"
                    value={strategy}
                    aria-describedby="strategy-help"
                    onChange={(e) => {
                      invalidate()
                      setStrategy(e.target.value as Strategy)
                    }}
                  >
                    {Object.entries(strategies).map(([id, [label]]) => (
                      <option key={id} value={id}>
                        {label}
                      </option>
                    ))}
                  </select>
                  <ChevronDown size={16} />
                </div>
                <p id="strategy-help">{strategies[strategy][1]}</p>
              </div>
              <button
                className="primary"
                disabled={!canRun}
                onClick={() => run(problem, strategy, true)}
              >
                {waiting ? (
                  <LoaderCircle className="spin" size={16} />
                ) : (
                  <Play size={15} fill="currentColor" />
                )}
                {waiting ? 'Searching…' : 'Run proof'}
                <kbd aria-hidden>⌘ ↵</kbd>
              </button>
            </div>
          </section>

          <section className="panel result" aria-label="Result" ref={output}>
            {state.mode === 'done' ? (
              <ProofPanel
                proof={state.proof}
                hint={current?.hint}
                latticeProblem={current?.illustration === 'lattice' ? current : undefined}
              >
                {current?.illustration === 'dinner' && <Dinner />}
              </ProofPanel>
            ) : (
              <>
                <div className="panel-header">
                  <h2>
                    <ListTree size={18} /> Proof
                  </h2>
                </div>
                <div className="placeholder" role="status">
                  {waiting ? (
                    <>
                      <LoaderCircle className="spin" />
                      <h3>Checking the argument…</h3>
                    </>
                  ) : state.mode === 'unavailable' ? (
                    <>
                      <h3>Prover unavailable</h3>
                      <p>Check that the Flask API is running locally.</p>
                      <button className="outline" onClick={() => run(problem, strategy)}>
                        Retry
                      </button>
                    </>
                  ) : failure ? (
                    <>
                      <h3>Check the input</h3>
                      <p>
                        {failure.field
                          ? 'Correct the highlighted formula and run the proof again.'
                          : failure.error}
                      </p>
                    </>
                  ) : (
                    <>
                      <h3>Ready to run</h3>
                      <p>Run a search for a proof or a counterexample.</p>
                    </>
                  )}
                </div>
              </>
            )}
          </section>
        </div>
      </main>
    </>
  )
}
