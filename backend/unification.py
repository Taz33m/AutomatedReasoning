"""
Unification Algorithm - Robinson's Unification for First-Order Logic
"""

from typing import Dict, Optional, Set
from logic_parser import Term, Literal


class Unification:
    """Implements the unification algorithm"""
    
    @staticmethod
    def unify(term1: Term, term2: Term, substitutions: Optional[Dict[str, Term]] = None) -> Optional[Dict[str, Term]]:
        """
        Unify two terms, returning substitutions if successful, None otherwise
        """
        if substitutions is None:
            substitutions = {}
        
        # Apply existing substitutions
        term1 = Unification._apply_substitution(term1, substitutions)
        term2 = Unification._apply_substitution(term2, substitutions)
        
        # If terms are identical, unification succeeds
        if term1 == term2:
            return substitutions
        
        # If term1 is a variable
        if term1.type == 'var':
            if Unification._occurs_check(term1.name, term2):
                return None  # Occurs check failed
            new_subs = substitutions.copy()
            new_subs[term1.name] = term2
            return new_subs
        
        # If term2 is a variable
        if term2.type == 'var':
            if Unification._occurs_check(term2.name, term1):
                return None  # Occurs check failed
            new_subs = substitutions.copy()
            new_subs[term2.name] = term1
            return new_subs
        
        # Both are functions
        if term1.type == 'func' and term2.type == 'func':
            if term1.name != term2.name or len(term1.args) != len(term2.args):
                return None  # Different functions or arity
            
            current_subs = substitutions.copy()
            for arg1, arg2 in zip(term1.args, term2.args):
                current_subs = Unification.unify(arg1, arg2, current_subs)
                if current_subs is None:
                    return None
            return current_subs
        
        # Constants or different types - can't unify
        return None
    
    @staticmethod
    def unify_literals(lit1: Literal, lit2: Literal) -> Optional[Dict[str, Term]]:
        """
        Unify two literals if they have opposite signs and same predicate
        """
        # Literals must have opposite signs to be complementary
        if lit1.negated == lit2.negated:
            return None
        
        # Predicates must match
        if lit1.predicate != lit2.predicate:
            return None
        
        # Number of terms must match
        if len(lit1.terms) != len(lit2.terms):
            return None
        
        # Unify all terms
        substitutions = {}
        for term1, term2 in zip(lit1.terms, lit2.terms):
            substitutions = Unification.unify(term1, term2, substitutions)
            if substitutions is None:
                return None
        
        return substitutions
    
    @staticmethod
    def _apply_substitution(term: Term, substitutions: Dict[str, Term]) -> Term:
        """Apply substitutions to a term"""
        if term.type == 'var' and term.name in substitutions:
            # Recursively apply substitutions
            return Unification._apply_substitution(substitutions[term.name], substitutions)
        elif term.type == 'func':
            new_args = [Unification._apply_substitution(arg, substitutions) for arg in term.args]
            return Term('func', term.name, new_args)
        return term
    
    @staticmethod
    def _occurs_check(var: str, term: Term) -> bool:
        """Check if variable occurs in term (prevents infinite structures)"""
        if term.type == 'var':
            return term.name == var
        elif term.type == 'func':
            return any(Unification._occurs_check(var, arg) for arg in term.args)
        return False
    
    @staticmethod
    def rename_variables(literal: Literal, suffix: str) -> Literal:
        """
        Rename all variables in a literal by adding a suffix
        Used to avoid variable name conflicts
        """
        def rename_term(term: Term) -> Term:
            if term.type == 'var':
                return Term('var', f"{term.name}_{suffix}")
            elif term.type == 'func':
                new_args = [rename_term(arg) for arg in term.args]
                return Term('func', term.name, new_args)
            return term
        
        new_terms = [rename_term(t) for t in literal.terms]
        return Literal(literal.predicate, new_terms, literal.negated)
    
    @staticmethod
    def standardize_apart(clause1_lits: list, clause2_lits: list) -> tuple:
        """
        Standardize variables apart to avoid conflicts between clauses
        Returns renamed versions of both clause literal lists
        """
        # Rename variables in clause2
        renamed_clause2 = []
        for lit in clause2_lits:
            renamed_clause2.append(Unification.rename_variables(lit, 'prime'))
        
        return clause1_lits, renamed_clause2
