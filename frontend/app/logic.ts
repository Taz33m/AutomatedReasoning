export const strategies = {
  hybrid: ['Hybrid', 'Try another strategy if a search limit interrupts the proof.'],
  unit_preference: ['Unit preference', 'Prefer shallow unit clauses, then concrete facts.'],
  size_weight: ['Size weight', 'Prioritize smaller clauses and simpler terms.'],
  breadth_first: ['Breadth first', 'Process clauses in the order they were generated.'],
  literal_selection: ['Literal selection', 'Limit which literals can cancel to reduce branching.'],
  set_of_support: [
    'Set of support',
    'Start from the negated hypothesis, then search unrestricted.',
  ],
}
export type Strategy = keyof typeof strategies
type SearchMethod = Strategy | 'ground_resolution'
export function methodName(method: SearchMethod) {
  return method === 'ground_resolution' ? 'Ground resolution' : strategies[method][0]
}
export type Problem = { axioms: string[]; hypothesis: string }
export type Step = {
  clause: string
  operation: 'axiom' | 'identity' | 'negated_goal' | 'resolution' | 'factoring' | 'instance'
  parent1: number | null
  parent2: number | null
  substitutions: Record<string, string>
  renaming: Record<string, string>
  pivots: string[]
  resolved_pivots: string[]
  axiom_index: number | null
  source: string | null
}
export type Table<T> = { name: string; arity: number; values: T[] }
export type Certificate = Problem & {
  model: {
    size: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8
    constants: Record<string, number>
    predicates: Table<boolean>[]
    functions: Table<number>[]
  }
}
export type Proof = {
  status: 'proved' | 'unknown' | 'counterexample'
  counterexample?: Certificate
  ground_proof?: Problem
  reason: string
  message: string
  strategy: SearchMethod
  trace: string
  statistics: { iterations: number; clauses_generated: number; max_clause_size: number }
  attempts?: { strategy: SearchMethod; reason: string }[]
  steps: Step[]
}
export type ProblemError = { error: string; column?: number; field?: string }

export function saveJSON(data: unknown, filename: string) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}

export const operators = [
  ['∀', 'forall', 'For every'],
  ['∃', 'exists', 'There exists'],
  ['¬', 'not', 'Negation'],
  ['∧', 'and', 'Conjunction'],
  ['∨', 'or', 'Disjunction'],
  ['→', 'implies', 'Implication'],
  ['↔', 'iff', 'If and only if'],
]
