'use client'

import { useState, useEffect } from 'react'
import { Play, Trash2, BookOpen, Settings, CheckCircle, XCircle, Clock } from 'lucide-react'
import Image from 'next/image'
import axios from 'axios'

const API_URL = 'http://localhost:5000/api'

interface Example {
  name: string
  description: string
  axioms: string[]
  hypothesis: string
}

interface ProofResult {
  proved: boolean
  message: string
  strategy: string
  trace: string
  statistics: {
    iterations: number
    clauses_generated: number
    max_clause_size: number
    heuristic_used: string
  }
  steps: Array<{
    clause: string
    operation: string
    parent1: number | null
    parent2: number | null
    substitutions: Record<string, string>
  }>
}

export default function Home() {
  const [axioms, setAxioms] = useState<string[]>([''])
  const [hypothesis, setHypothesis] = useState('')
  const [strategy, setStrategy] = useState('hybrid')
  const [result, setResult] = useState<ProofResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [examples, setExamples] = useState<Example[]>([])
  const [showExamples, setShowExamples] = useState(false)

  useEffect(() => {
    fetchExamples()
  }, [])

  const fetchExamples = async () => {
    try {
      const response = await axios.get(`${API_URL}/examples`)
      setExamples(response.data.examples)
    } catch (error) {
      console.error('Failed to fetch examples:', error)
    }
  }

  const addAxiom = () => {
    setAxioms([...axioms, ''])
  }

  const removeAxiom = (index: number) => {
    setAxioms(axioms.filter((_, i) => i !== index))
  }

  const updateAxiom = (index: number, value: string) => {
    const newAxioms = [...axioms]
    newAxioms[index] = value
    setAxioms(newAxioms)
  }

  const loadExample = (example: Example) => {
    setAxioms(example.axioms)
    setHypothesis(example.hypothesis)
    setShowExamples(false)
  }

  const prove = async () => {
    setLoading(true)
    setResult(null)

    try {
      const response = await axios.post(`${API_URL}/prove`, {
        axioms: axioms.filter(a => a.trim() !== ''),
        hypothesis,
        strategy
      })
      setResult(response.data)
    } catch (error: any) {
      setResult({
        proved: false,
        message: error.response?.data?.error || 'Failed to connect to server',
        strategy: strategy,
        trace: error.response?.data?.traceback || '',
        statistics: {
          iterations: 0,
          clauses_generated: 0,
          max_clause_size: 0,
          heuristic_used: strategy
        },
        steps: []
      })
    } finally {
      setLoading(false)
    }
  }

  const clear = () => {
    setAxioms([''])
    setHypothesis('')
    setResult(null)
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-purple-100 to-violet-50">
      {/* Header */}
      <header className="border-b border-accent/20 bg-white/90 backdrop-blur-sm sticky top-0 z-10 shadow-lg shadow-violet-500/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="h-1 bg-gradient-to-r from-indigo-600 via-violet-600 to-purple-600 absolute top-0 left-0 right-0"></div>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="relative">
                <Image src="/shield.png" alt="Shield Logo" width={48} height={48} className="drop-shadow-lg" />
              </div>
              <div>
                <h1 className="text-2xl font-black text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600" style={{fontFamily: 'Inter, sans-serif', letterSpacing: '0.02em'}}>HYBRID <span className="font-light">Theorem Prover</span></h1>
                <p className="text-sm text-violet-600/70 font-medium">Resolution-based automated reasoning</p>
              </div>
            </div>
            <button
              onClick={() => setShowExamples(!showExamples)}
              className="flex items-center space-x-2 px-4 py-2 bg-secondary text-secondary-foreground rounded-lg hover:bg-secondary/80 transition-colors"
            >
              <BookOpen className="h-5 w-5" />
              <span>Examples</span>
            </button>
          </div>
        </div>
      </header>

      {/* Examples Modal */}
      {showExamples && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-2xl max-w-2xl w-full max-h-[80vh] overflow-y-auto">
            <div className="p-6 border-b sticky top-0 bg-white">
              <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold">Example Problems</h2>
                <button
                  onClick={() => setShowExamples(false)}
                  className="text-gray-400 hover:text-gray-600"
                >
                  ✕
                </button>
              </div>
            </div>
            <div className="p-6 space-y-4">
              {examples.map((example, idx) => (
                <div
                  key={idx}
                  onClick={() => loadExample(example)}
                  className="p-4 border rounded-lg hover:border-primary cursor-pointer transition-all hover:shadow-md"
                >
                  <h3 className="font-semibold text-lg">{example.name}</h3>
                  <p className="text-sm text-gray-600 mt-1">{example.description}</p>
                  <div className="mt-3 text-xs text-gray-500">
                    <div><strong>Axioms:</strong> {example.axioms.length}</div>
                    <div className="truncate"><strong>Hypothesis:</strong> {example.hypothesis}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Input Section */}
          <div className="space-y-6">
            <div className="bg-white rounded-xl shadow-lg shadow-violet-500/10 p-6 border border-accent/10">
              <h2 className="text-xl font-bold mb-4 flex items-center text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600">
                <Settings className="h-5 w-5 mr-2 text-violet-600" />
                Logic Setup
              </h2>

              {/* Axioms */}
              <div className="space-y-3 mb-6">
                <label className="block text-sm font-medium text-gray-700">
                  Axioms (Knowledge Base)
                </label>
                {axioms.map((axiom, idx) => (
                  <div key={idx} className="flex space-x-2">
                    <input
                      type="text"
                      value={axiom}
                      onChange={(e) => updateAxiom(idx, e.target.value)}
                      placeholder="e.g., forall x (Human(x) implies Mortal(x))"
                      className="flex-1 px-4 py-2 border border-violet-200 rounded-lg focus:ring-2 focus:ring-violet-500 focus:border-accent/50 outline-none transition-all"
                    />
                    {axioms.length > 1 && (
                      <button
                        onClick={() => removeAxiom(idx)}
                        className="px-3 py-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                      >
                        <Trash2 className="h-5 w-5" />
                      </button>
                    )}
                  </div>
                ))}
                <button
                  onClick={addAxiom}
                  className="w-full px-4 py-2 border-2 border-dashed border-violet-200 rounded-lg text-violet-600 hover:border-accent hover:text-accent-foreground hover:bg-accent/5 transition-all"
                >
                  + Add Axiom
                </button>
              </div>

              {/* Hypothesis */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Hypothesis (To Prove)
                </label>
                <input
                  type="text"
                  value={hypothesis}
                  onChange={(e) => setHypothesis(e.target.value)}
                  placeholder="e.g., Mortal(Socrates)"
                  className="w-full px-4 py-2 border border-violet-200 rounded-lg focus:ring-2 focus:ring-violet-500 focus:border-accent/50 outline-none transition-all"
                />
              </div>

              {/* Strategy Selection */}
              <div className="mb-6">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Proof Strategy
                </label>
                <select
                  value={strategy}
                  onChange={(e) => setStrategy(e.target.value)}
                  className="w-full px-4 py-2 border border-violet-200 rounded-lg focus:ring-2 focus:ring-violet-500 focus:border-accent/50 outline-none transition-all"
                >
                  <option value="hybrid">Hybrid (Try Multiple)</option>
                  <option value="unit_preference">Unit Preference</option>
                  <option value="size_weight">Size Weight</option>
                  <option value="breadth_first">Breadth First</option>
                  <option value="set_of_support">Set of Support</option>
                </select>
              </div>

              {/* Action Buttons */}
              <div className="flex space-x-3">
                <button
                  onClick={prove}
                  disabled={loading || !hypothesis || axioms.every(a => !a.trim())}
                  className="flex-1 flex items-center justify-center space-x-2 px-6 py-3 bg-gradient-to-r from-indigo-600 to-violet-600 text-white rounded-lg hover:from-indigo-700 hover:to-violet-700 hover:shadow-lg hover:shadow-violet-500/50 disabled:opacity-50 disabled:cursor-not-allowed transition-all font-bold animate-pulse-subtle"
                >
                  {loading ? (
                    <>
                      <Clock className="h-5 w-5 animate-spin" />
                      <span>Proving...</span>
                    </>
                  ) : (
                    <>
                      <Play className="h-5 w-5" />
                      <span>Prove</span>
                    </>
                  )}
                </button>
                <button
                  onClick={clear}
                  className="px-6 py-3 border border-violet-200 text-violet-700 rounded-lg hover:bg-violet-50 hover:border-accent transition-all font-medium"
                >
                  Clear
                </button>
              </div>
            </div>

            {/* Syntax Help */}
            <div className="bg-gradient-to-br from-violet-50 to-purple-50 border border-accent/30 rounded-xl p-4 shadow-md shadow-violet-500/5">
              <h3 className="font-bold text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600 mb-2">Syntax Guide</h3>
              <div className="text-sm text-violet-800 space-y-1">
                <div><code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">forall x</code> - Universal quantifier</div>
                <div><code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">exists x</code> - Existential quantifier</div>
                <div><code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">and</code>, <code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">or</code>, <code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">not</code> - Logical operators</div>
                <div><code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">implies</code>, <code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">iff</code> - Implications</div>
                <div><code className="bg-white/80 px-2 py-0.5 rounded border border-accent/20">P(x)</code> - Predicate with variable</div>
              </div>
            </div>
          </div>

          {/* Results Section */}
          <div className="space-y-6">
            {result && (
              <>
                {/* Result Status */}
                <div className={`rounded-xl shadow-lg shadow-violet-500/10 p-6 border-2 ${
                  result.proved 
                    ? 'bg-gradient-to-br from-green-50 to-emerald-50 border-accent' 
                    : 'bg-gradient-to-br from-red-50 to-rose-50 border-red-300'
                }`}>
                  <div className="flex items-start space-x-3">
                    {result.proved ? (
                      <CheckCircle className="h-8 w-8 text-green-600 flex-shrink-0" />
                    ) : (
                      <XCircle className="h-8 w-8 text-red-600 flex-shrink-0" />
                    )}
                    <div>
                      <h2 className={`text-xl font-bold ${
                        result.proved ? 'text-green-900' : 'text-red-900'
                      }`}>
                        {result.proved ? 'Proved!' : 'Not Proved'}
                      </h2>
                      <p className={`mt-1 ${
                        result.proved ? 'text-green-700' : 'text-red-700'
                      }`}>
                        {result.message}
                      </p>
                      {result.strategy && (
                        <p className="mt-2 text-sm text-gray-600">
                          Strategy: <strong>{result.strategy}</strong>
                        </p>
                      )}
                    </div>
                  </div>
                </div>

                {/* Statistics */}
                <div className="bg-white rounded-xl shadow-lg shadow-violet-500/10 p-6 border border-accent/10">
                  <h3 className="text-lg font-bold text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600 mb-4">Statistics</h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-gradient-to-br from-indigo-50 to-violet-50 border border-accent/20 rounded-lg p-3">
                      <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 to-violet-600">
                        {result.statistics.iterations}
                      </div>
                      <div className="text-sm text-violet-700 font-medium">Iterations</div>
                    </div>
                    <div className="bg-gradient-to-br from-violet-50 to-purple-50 border border-accent/20 rounded-lg p-3">
                      <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-violet-600 to-purple-600">
                        {result.statistics.clauses_generated}
                      </div>
                      <div className="text-sm text-purple-700 font-medium">Clauses Generated</div>
                    </div>
                    <div className="bg-gradient-to-br from-emerald-50 to-teal-50 border border-accent/20 rounded-lg p-3">
                      <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-emerald-600 to-teal-600">
                        {result.statistics.max_clause_size}
                      </div>
                      <div className="text-sm text-teal-700 font-medium">Max Clause Size</div>
                    </div>
                    <div className="bg-gradient-to-br from-amber-50 to-yellow-50 border border-accent/20 rounded-lg p-3">
                      <div className="text-2xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-amber-600 to-yellow-600">
                        {result.steps.length}
                      </div>
                      <div className="text-sm text-amber-700 font-medium">Proof Steps</div>
                    </div>
                  </div>
                </div>

                {/* Proof Trace */}
                <div className="bg-white rounded-xl shadow-lg shadow-violet-500/10 p-6 border border-accent/10">
                  <h3 className="text-lg font-bold text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600 mb-4">Proof Trace</h3>
                  <div className="bg-gradient-to-br from-indigo-950 to-violet-900 text-emerald-400 p-4 rounded-lg font-mono text-xs overflow-x-auto max-h-96 overflow-y-auto border border-accent/20">
                    <pre>{result.trace}</pre>
                  </div>
                </div>

                {/* Proof Steps */}
                {result.steps.length > 0 && (
                  <div className="bg-white rounded-xl shadow-lg shadow-violet-500/10 p-6 border border-accent/10">
                    <h3 className="text-lg font-bold text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600 mb-4">Detailed Steps</h3>
                    <div className="space-y-2 max-h-96 overflow-y-auto">
                      {result.steps.map((step, idx) => (
                        <div
                          key={idx}
                          className={`p-3 rounded-lg border transition-all ${
                            step.operation === 'axiom'
                              ? 'bg-gradient-to-r from-indigo-50 to-violet-50 border-accent/40'
                              : 'bg-violet-50/30 border-violet-200'
                          }`}
                        >
                          <div className="flex items-start justify-between">
                            <div className="flex-1">
                              <div className="text-sm font-bold text-violet-900">
                                Step {idx}: {step.operation}
                              </div>
                              <div className="text-sm text-violet-700 mt-1 font-mono">
                                {step.clause}
                              </div>
                              {step.operation === 'resolution' && (
                                <div className="text-xs text-violet-600/70 mt-1">
                                  From steps {step.parent1} and {step.parent2}
                                  {Object.keys(step.substitutions).length > 0 && (
                                    <span> with θ = {JSON.stringify(step.substitutions)}</span>
                                  )}
                                </div>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}

            {!result && !loading && (
              <div className="bg-white rounded-xl shadow-lg shadow-violet-500/10 p-12 text-center border border-accent/10">
                <div className="relative inline-block mb-6">
                  <Image src="/shield.png" alt="Shield" width={80} height={80} className="mx-auto opacity-30" />
                </div>
                <h3 className="text-xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-indigo-700 to-violet-600 mb-2">
                  Ready to Prove
                </h3>
                <p className="text-violet-600/60">
                  Enter axioms and a hypothesis, then click Prove to start
                </p>
              </div>
            )}
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="mt-16 border-t border-accent/20 bg-white/90 backdrop-blur-sm">
        <div className="h-1 bg-gradient-to-r from-indigo-600 via-violet-600 to-purple-600"></div>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <p className="text-center text-sm text-violet-600/70 font-medium">
            <span className="font-bold">HYBRID</span> <span className="font-light">Theorem Prover</span> - Resolution-based automated reasoning with heuristic optimization
          </p>
        </div>
      </footer>
    </div>
  )
}
