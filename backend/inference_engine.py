"""
Resolution-Based Inference Engine with Heuristic Search
Implements Robinson's Resolution Algorithm with optimization
"""

import heapq
from typing import List, Set, Tuple, Optional, Dict
from dataclasses import dataclass, field
from logic_parser import Clause, Literal, LogicParser
from unification import Unification


@dataclass
class ProofStep:
    """Represents a step in the proof"""
    clause: Clause
    parent1_idx: Optional[int] = None
    parent2_idx: Optional[int] = None
    operation: str = "axiom"
    substitutions: Dict = field(default_factory=dict)
    
    def __str__(self):
        if self.operation == "axiom":
            return f"Axiom: {self.clause}"
        else:
            subs_str = ", ".join(f"{k}={v}" for k, v in self.substitutions.items()) if self.substitutions else "none"
            return f"Resolution({self.parent1_idx}, {self.parent2_idx}) with θ=[{subs_str}]: {self.clause}"


@dataclass(order=True)
class ScoredClause:
    """Clause with a heuristic score for priority queue"""
    score: float
    clause: Clause = field(compare=False)
    step_idx: int = field(compare=False)


class InferenceEngine:
    """Resolution-based theorem prover with heuristic search"""
    
    def __init__(self, heuristic: str = "breadth_first"):
        """
        Initialize inference engine
        
        Args:
            heuristic: Search strategy - 'breadth_first', 'unit_preference', 'set_of_support', 'size_weight'
        """
        self.heuristic = heuristic
        self.parser = LogicParser()
        self.proof_steps: List[ProofStep] = []
        self.clause_set: Set[Clause] = set()
        self.max_iterations = 10000
        self.iteration_count = 0
        
    def prove(self, axioms: List[str], hypothesis: str) -> Tuple[bool, str, List[ProofStep]]:
        """
        Prove a hypothesis from axioms using resolution refutation
        
        Args:
            axioms: List of axiom statements
            hypothesis: Hypothesis to prove
            
        Returns:
            (proved, result_message, proof_steps)
        """
        self.proof_steps = []
        self.clause_set = set()
        self.iteration_count = 0
        
        try:
            # Parse axioms into clauses
            axiom_clauses = []
            for axiom in axioms:
                clauses = self.parser.parse(axiom)
                if isinstance(clauses, list):
                    axiom_clauses.extend(clauses)
                else:
                    axiom_clauses.append(clauses)
            
            # Negate hypothesis and parse
            negated_hypothesis = f"not ({hypothesis})"
            hypothesis_clauses = self.parser.parse(negated_hypothesis)
            if not isinstance(hypothesis_clauses, list):
                hypothesis_clauses = [hypothesis_clauses]
            
            # Initialize knowledge base
            all_clauses = axiom_clauses + hypothesis_clauses
            
            # Add initial clauses as proof steps
            for clause in all_clauses:
                self.proof_steps.append(ProofStep(clause, operation="axiom"))
                self.clause_set.add(clause)
            
            # Perform resolution
            result = self._resolution_refutation(all_clauses)
            
            if result:
                return True, "Proved: Hypothesis follows from axioms", self.proof_steps
            else:
                return False, "Inconclusive: Could not prove or disprove within iteration limit", self.proof_steps
                
        except Exception as e:
            return False, f"Error during proof: {str(e)}", self.proof_steps
    
    def _resolution_refutation(self, initial_clauses: List[Clause]) -> bool:
        """
        Perform resolution refutation to find empty clause
        Returns True if empty clause is derived (proof found)
        """
        # Priority queue for clauses to process
        queue = []
        
        # Add initial clauses to queue with scores
        for idx, clause in enumerate(initial_clauses):
            score = self._heuristic_score(clause)
            heapq.heappush(queue, ScoredClause(score, clause, idx))
        
        processed = set()
        
        while queue and self.iteration_count < self.max_iterations:
            self.iteration_count += 1
            
            # Get highest priority clause
            scored_clause = heapq.heappop(queue)
            clause1 = scored_clause.clause
            clause1_idx = scored_clause.step_idx
            
            # Skip if already processed
            clause1_str = str(clause1)
            if clause1_str in processed:
                continue
            processed.add(clause1_str)
            
            # Try to resolve with all other clauses
            # Create a snapshot to avoid "set changed size during iteration" error
            clause_set_snapshot = list(self.clause_set)
            for clause2_idx, clause2 in enumerate(clause_set_snapshot):
                # Resolve the two clauses
                resolvents = self._resolve(clause1, clause2)
                
                for resolvent, substitutions in resolvents:
                    # Check if we derived the empty clause
                    if resolvent.is_empty():
                        # Found proof!
                        self.proof_steps.append(ProofStep(
                            resolvent,
                            parent1_idx=clause1_idx,
                            parent2_idx=clause2_idx,
                            operation="resolution",
                            substitutions=substitutions
                        ))
                        return True
                    
                    # Check if resolvent is new
                    if resolvent not in self.clause_set:
                        self.clause_set.add(resolvent)
                        step_idx = len(self.proof_steps)
                        self.proof_steps.append(ProofStep(
                            resolvent,
                            parent1_idx=clause1_idx,
                            parent2_idx=clause2_idx,
                            operation="resolution",
                            substitutions=substitutions
                        ))
                        
                        # Add to queue with heuristic score
                        score = self._heuristic_score(resolvent)
                        heapq.heappush(queue, ScoredClause(score, resolvent, step_idx))
        
        return False  # Could not derive empty clause
    
    def _resolve(self, clause1: Clause, clause2: Clause) -> List[Tuple[Clause, Dict]]:
        """
        Resolve two clauses, returning all possible resolvents
        
        Returns:
            List of (resolvent_clause, substitutions) tuples
        """
        resolvents = []
        
        # Standardize variables apart
        lits1, lits2 = Unification.standardize_apart(clause1.literals, clause2.literals)
        
        # Try to unify each pair of complementary literals
        for i, lit1 in enumerate(lits1):
            for j, lit2 in enumerate(lits2):
                # Try to unify
                substitutions = Unification.unify_literals(lit1, lit2)
                
                if substitutions is not None:
                    # Create resolvent
                    # Remove the unified literals and combine the rest
                    remaining_lits1 = [lits1[k] for k in range(len(lits1)) if k != i]
                    remaining_lits2 = [lits2[k] for k in range(len(lits2)) if k != j]
                    
                    # Apply substitutions to remaining literals
                    all_remaining = remaining_lits1 + remaining_lits2
                    substituted_lits = [lit.substitute(substitutions) for lit in all_remaining]
                    
                    # Remove duplicates
                    unique_lits = []
                    for lit in substituted_lits:
                        if lit not in unique_lits:
                            unique_lits.append(lit)
                    
                    # Check for tautologies (P ∨ ¬P)
                    is_tautology = False
                    for lit in unique_lits:
                        if lit.negate() in unique_lits:
                            is_tautology = True
                            break
                    
                    if not is_tautology:
                        resolvent = Clause(unique_lits)
                        resolvents.append((resolvent, substitutions))
        
        return resolvents
    
    def _heuristic_score(self, clause: Clause) -> float:
        """
        Calculate heuristic score for a clause (lower is better)
        """
        if self.heuristic == "breadth_first":
            # BFS - all clauses have equal priority
            return 1.0
        
        elif self.heuristic == "unit_preference":
            # Prefer unit clauses (single literal)
            if len(clause.literals) == 1:
                return 0.0
            else:
                return float(len(clause.literals))
        
        elif self.heuristic == "size_weight":
            # Prefer smaller clauses
            return float(len(clause.literals))
        
        elif self.heuristic == "set_of_support":
            # Simplified set-of-support (would need more context for full implementation)
            # Prefer clauses with fewer literals
            return float(len(clause.literals))
        
        else:
            return 1.0
    
    def get_proof_trace(self) -> str:
        """
        Generate human-readable proof trace
        """
        trace = []
        trace.append("=" * 60)
        trace.append("PROOF TRACE")
        trace.append("=" * 60)
        trace.append("")
        
        for idx, step in enumerate(self.proof_steps):
            trace.append(f"Step {idx}: {step}")
            
            if step.clause.is_empty():
                trace.append("")
                trace.append("=" * 60)
                trace.append("EMPTY CLAUSE DERIVED - PROOF COMPLETE")
                trace.append("=" * 60)
                break
        
        trace.append("")
        trace.append(f"Total iterations: {self.iteration_count}")
        trace.append(f"Clauses generated: {len(self.proof_steps)}")
        
        return "\n".join(trace)
    
    def get_statistics(self) -> Dict:
        """Get proof statistics"""
        return {
            "iterations": self.iteration_count,
            "clauses_generated": len(self.proof_steps),
            "max_clause_size": max(len(step.clause.literals) for step in self.proof_steps) if self.proof_steps else 0,
            "heuristic_used": self.heuristic
        }


class HybridProver:
    """
    Hybrid theorem prover that tries multiple strategies
    """
    
    def __init__(self):
        self.strategies = [
            "unit_preference",
            "size_weight",
            "breadth_first",
            "set_of_support"
        ]
    
    def prove(self, axioms: List[str], hypothesis: str, timeout_per_strategy: int = 5000) -> Dict:
        """
        Try multiple strategies and return best result
        """
        results = []
        
        for strategy in self.strategies:
            engine = InferenceEngine(heuristic=strategy)
            engine.max_iterations = timeout_per_strategy
            
            proved, message, steps = engine.prove(axioms, hypothesis)
            stats = engine.get_statistics()
            
            results.append({
                "strategy": strategy,
                "proved": proved,
                "message": message,
                "steps": steps,
                "statistics": stats,
                "trace": engine.get_proof_trace()
            })
            
            # If we found a proof, return immediately
            if proved:
                return results[-1]
        
        # Return the best result (prefer proved, then fewest iterations)
        best_result = max(results, key=lambda r: (r["proved"], -r["statistics"]["iterations"]))
        return best_result
