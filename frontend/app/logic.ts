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
export type Problem = { axioms: string[]; hypothesis: string }
export type Step = {
  clause: string
  operation: 'axiom' | 'identity' | 'negated_goal' | 'resolution' | 'factoring'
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
  reason: string
  message: string
  strategy: Strategy
  trace: string
  statistics: { iterations: number; clauses_generated: number; max_clause_size: number }
  attempts?: { strategy: Strategy; reason: string }[]
  steps: Step[]
}
export type ProblemError = { error: string; column?: number; field?: string }

export const operators = [
  ['∀', 'forall', 'For every'],
  ['∃', 'exists', 'There exists'],
  ['¬', 'not', 'Negation'],
  ['∧', 'and', 'Conjunction'],
  ['∨', 'or', 'Disjunction'],
  ['→', 'implies', 'Implication'],
  ['↔', 'iff', 'If and only if'],
]
