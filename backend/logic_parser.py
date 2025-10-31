"""
Logic Parser - Converts first-order logic statements to internal representation
Supports: ∀, ∃, ∧, ∨, ¬, →, ↔
"""

import re
from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class NodeType(Enum):
    PREDICATE = "predicate"
    AND = "and"
    OR = "or"
    NOT = "not"
    IMPLIES = "implies"
    IFF = "iff"
    FORALL = "forall"
    EXISTS = "exists"
    VARIABLE = "variable"
    CONSTANT = "constant"
    FUNCTION = "function"


@dataclass
class Term:
    """Represents a term (variable, constant, or function)"""
    type: str  # 'var', 'const', 'func'
    name: str
    args: List['Term'] = None
    
    def __post_init__(self):
        if self.args is None:
            self.args = []
    
    def __str__(self):
        if self.type == 'func' and self.args:
            args_str = ', '.join(str(arg) for arg in self.args)
            return f"{self.name}({args_str})"
        return self.name
    
    def __hash__(self):
        return hash((self.type, self.name, tuple(self.args)))
    
    def __eq__(self, other):
        return (isinstance(other, Term) and 
                self.type == other.type and 
                self.name == other.name and 
                self.args == other.args)
    
    def get_variables(self) -> Set[str]:
        """Get all variables in this term"""
        if self.type == 'var':
            return {self.name}
        elif self.type == 'func':
            vars_set = set()
            for arg in self.args:
                vars_set.update(arg.get_variables())
            return vars_set
        return set()
    
    def substitute(self, var: str, replacement: 'Term') -> 'Term':
        """Substitute a variable with a term"""
        if self.type == 'var' and self.name == var:
            return replacement
        elif self.type == 'func':
            new_args = [arg.substitute(var, replacement) for arg in self.args]
            return Term('func', self.name, new_args)
        return self


@dataclass
class Literal:
    """Represents a literal (predicate or negated predicate)"""
    predicate: str
    terms: List[Term]
    negated: bool = False
    
    def __str__(self):
        terms_str = ', '.join(str(t) for t in self.terms)
        pred_str = f"{self.predicate}({terms_str})" if self.terms else self.predicate
        return f"¬{pred_str}" if self.negated else pred_str
    
    def __hash__(self):
        return hash((self.predicate, tuple(self.terms), self.negated))
    
    def __eq__(self, other):
        return (isinstance(other, Literal) and 
                self.predicate == other.predicate and 
                self.terms == other.terms and 
                self.negated == other.negated)
    
    def negate(self) -> 'Literal':
        """Return the negation of this literal"""
        return Literal(self.predicate, self.terms, not self.negated)
    
    def get_variables(self) -> Set[str]:
        """Get all variables in this literal"""
        vars_set = set()
        for term in self.terms:
            vars_set.update(term.get_variables())
        return vars_set
    
    def substitute(self, substitutions: Dict[str, Term]) -> 'Literal':
        """Apply substitutions to this literal"""
        new_terms = []
        for term in self.terms:
            new_term = term
            for var, replacement in substitutions.items():
                new_term = new_term.substitute(var, replacement)
            new_terms.append(new_term)
        return Literal(self.predicate, new_terms, self.negated)


@dataclass
class Clause:
    """Represents a clause (disjunction of literals)"""
    literals: List[Literal]
    
    def __str__(self):
        if not self.literals:
            return "□"  # Empty clause (contradiction)
        return ' ∨ '.join(str(lit) for lit in self.literals)
    
    def __hash__(self):
        return hash(tuple(sorted(self.literals, key=str)))
    
    def __eq__(self, other):
        return isinstance(other, Clause) and set(self.literals) == set(other.literals)
    
    def is_empty(self) -> bool:
        return len(self.literals) == 0
    
    def get_variables(self) -> Set[str]:
        """Get all variables in this clause"""
        vars_set = set()
        for lit in self.literals:
            vars_set.update(lit.get_variables())
        return vars_set
    
    def substitute(self, substitutions: Dict[str, Term]) -> 'Clause':
        """Apply substitutions to this clause"""
        new_literals = [lit.substitute(substitutions) for lit in self.literals]
        return Clause(new_literals)


class LogicParser:
    """Parse first-order logic statements into internal representation"""
    
    def __init__(self):
        self.var_counter = 0
        
    def parse(self, statement: str) -> Clause:
        """Parse a logic statement and convert to CNF clause"""
        # Normalize the statement
        statement = self._normalize_statement(statement)
        
        # Tokenize
        tokens = self._tokenize(statement)
        
        # Parse to AST
        ast = self._parse_tokens(tokens)
        
        # Convert to CNF
        cnf_clauses = self._to_cnf(ast)
        
        return cnf_clauses
    
    def _normalize_statement(self, stmt: str) -> str:
        """Normalize statement for parsing"""
        # Replace common symbols with standard ones
        replacements = {
            '∀': 'forall ',
            '∃': 'exists ',
            '∧': ' and ',
            '∨': ' or ',
            '¬': 'not ',
            '→': ' implies ',
            '↔': ' iff ',
            '⊃': ' implies ',
            '⊤': 'true',
            '⊥': 'false',
        }
        
        for old, new in replacements.items():
            stmt = stmt.replace(old, new)
        
        return stmt.strip()
    
    def _tokenize(self, stmt: str) -> List[str]:
        """Tokenize the statement"""
        # Define token patterns
        patterns = [
            r'\bforall\b',
            r'\bexists\b',
            r'\band\b',
            r'\bor\b',
            r'\bnot\b',
            r'\bimplies\b',
            r'\biff\b',
            r'\btrue\b',
            r'\bfalse\b',
            r'\(',
            r'\)',
            r',',
            r'[A-Z][a-zA-Z0-9_]*\([^)]*\)',  # Predicates/Functions with args
            r'[A-Z][a-zA-Z0-9_]*',  # Predicates without args
            r'[a-z][a-zA-Z0-9_]*',  # Variables/constants
        ]
        
        pattern = '|'.join(f'({p})' for p in patterns)
        tokens = []
        
        for match in re.finditer(pattern, stmt):
            token = match.group(0).strip()
            if token:
                tokens.append(token)
        
        return tokens
    
    def _parse_tokens(self, tokens: List[str]) -> dict:
        """Parse tokens into AST"""
        self.tokens = tokens
        self.pos = 0
        return self._parse_formula()
    
    def _current_token(self) -> Optional[str]:
        """Get current token"""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None
    
    def _consume_token(self) -> str:
        """Consume and return current token"""
        token = self._current_token()
        self.pos += 1
        return token
    
    def _parse_formula(self) -> dict:
        """Parse a formula"""
        token = self._current_token()
        
        if token == 'forall':
            return self._parse_quantifier('forall')
        elif token == 'exists':
            return self._parse_quantifier('exists')
        elif token == 'not':
            self._consume_token()
            return {'type': NodeType.NOT, 'operand': self._parse_formula()}
        elif token == '(':
            self._consume_token()
            formula = self._parse_formula()
            self._consume_token()  # consume ')'
            
            # Check for binary operators
            op_token = self._current_token()
            if op_token in ['and', 'or', 'implies', 'iff']:
                self._consume_token()
                right = self._parse_formula()
                op_type = {
                    'and': NodeType.AND,
                    'or': NodeType.OR,
                    'implies': NodeType.IMPLIES,
                    'iff': NodeType.IFF
                }[op_token]
                return {'type': op_type, 'left': formula, 'right': right}
            
            return formula
        else:
            # Must be a predicate
            predicate = self._parse_predicate()
            
            # Check for binary operators
            op_token = self._current_token()
            if op_token in ['and', 'or', 'implies', 'iff']:
                self._consume_token()
                right = self._parse_formula()
                op_type = {
                    'and': NodeType.AND,
                    'or': NodeType.OR,
                    'implies': NodeType.IMPLIES,
                    'iff': NodeType.IFF
                }[op_token]
                return {'type': op_type, 'left': predicate, 'right': right}
            
            return predicate
    
    def _parse_quantifier(self, quant_type: str) -> dict:
        """Parse a quantified formula"""
        self._consume_token()  # consume 'forall' or 'exists'
        var = self._consume_token()
        formula = self._parse_formula()
        
        node_type = NodeType.FORALL if quant_type == 'forall' else NodeType.EXISTS
        return {'type': node_type, 'variable': var, 'formula': formula}
    
    def _parse_predicate(self) -> dict:
        """Parse a predicate"""
        token = self._consume_token()
        
        # Check if it has arguments
        if '(' in token:
            # Parse predicate with arguments
            match = re.match(r'([A-Z][a-zA-Z0-9_]*)\((.*)\)', token)
            if match:
                pred_name = match.group(1)
                args_str = match.group(2)
                terms = self._parse_terms(args_str)
                return {'type': NodeType.PREDICATE, 'name': pred_name, 'terms': terms}
        else:
            # Predicate without arguments
            return {'type': NodeType.PREDICATE, 'name': token, 'terms': []}
        
        raise ValueError(f"Invalid predicate: {token}")
    
    def _parse_terms(self, args_str: str) -> List[Term]:
        """Parse terms from argument string"""
        if not args_str.strip():
            return []
        
        terms = []
        args = [arg.strip() for arg in args_str.split(',')]
        
        for arg in args:
            # Check if it's a function
            if '(' in arg:
                match = re.match(r'([a-z][a-zA-Z0-9_]*)\((.*)\)', arg)
                if match:
                    func_name = match.group(1)
                    func_args_str = match.group(2)
                    func_args = self._parse_terms(func_args_str)
                    terms.append(Term('func', func_name, func_args))
            else:
                # Variable or constant (lowercase = variable, uppercase in args = constant)
                if arg[0].islower():
                    terms.append(Term('var', arg))
                else:
                    terms.append(Term('const', arg))
        
        return terms
    
    def _to_cnf(self, ast: dict) -> List[Clause]:
        """Convert AST to Conjunctive Normal Form (CNF)"""
        # Step 1: Eliminate implications and biconditionals
        ast = self._eliminate_implications(ast)
        
        # Step 2: Move negations inward (De Morgan's laws)
        ast = self._move_negations_inward(ast)
        
        # Step 3: Skolemize (eliminate existential quantifiers)
        ast = self._skolemize(ast)
        
        # Step 4: Drop universal quantifiers
        ast = self._drop_universal_quantifiers(ast)
        
        # Step 5: Distribute OR over AND
        ast = self._distribute_or_over_and(ast)
        
        # Step 6: Convert to clause form
        clauses = self._to_clause_form(ast)
        
        return clauses
    
    def _eliminate_implications(self, ast: dict) -> dict:
        """Eliminate implications and biconditionals"""
        if ast['type'] == NodeType.IMPLIES:
            # A → B ≡ ¬A ∨ B
            left = self._eliminate_implications(ast['left'])
            right = self._eliminate_implications(ast['right'])
            return {
                'type': NodeType.OR,
                'left': {'type': NodeType.NOT, 'operand': left},
                'right': right
            }
        elif ast['type'] == NodeType.IFF:
            # A ↔ B ≡ (A → B) ∧ (B → A)
            left = self._eliminate_implications(ast['left'])
            right = self._eliminate_implications(ast['right'])
            return {
                'type': NodeType.AND,
                'left': {
                    'type': NodeType.OR,
                    'left': {'type': NodeType.NOT, 'operand': left},
                    'right': right
                },
                'right': {
                    'type': NodeType.OR,
                    'left': {'type': NodeType.NOT, 'operand': right},
                    'right': left
                }
            }
        elif ast['type'] in [NodeType.AND, NodeType.OR]:
            return {
                'type': ast['type'],
                'left': self._eliminate_implications(ast['left']),
                'right': self._eliminate_implications(ast['right'])
            }
        elif ast['type'] == NodeType.NOT:
            return {
                'type': NodeType.NOT,
                'operand': self._eliminate_implications(ast['operand'])
            }
        elif ast['type'] in [NodeType.FORALL, NodeType.EXISTS]:
            return {
                'type': ast['type'],
                'variable': ast['variable'],
                'formula': self._eliminate_implications(ast['formula'])
            }
        else:
            return ast
    
    def _move_negations_inward(self, ast: dict) -> dict:
        """Apply De Morgan's laws to move negations inward"""
        if ast['type'] == NodeType.NOT:
            operand = ast['operand']
            
            if operand['type'] == NodeType.NOT:
                # ¬¬A ≡ A
                return self._move_negations_inward(operand['operand'])
            elif operand['type'] == NodeType.AND:
                # ¬(A ∧ B) ≡ ¬A ∨ ¬B
                return {
                    'type': NodeType.OR,
                    'left': self._move_negations_inward({'type': NodeType.NOT, 'operand': operand['left']}),
                    'right': self._move_negations_inward({'type': NodeType.NOT, 'operand': operand['right']})
                }
            elif operand['type'] == NodeType.OR:
                # ¬(A ∨ B) ≡ ¬A ∧ ¬B
                return {
                    'type': NodeType.AND,
                    'left': self._move_negations_inward({'type': NodeType.NOT, 'operand': operand['left']}),
                    'right': self._move_negations_inward({'type': NodeType.NOT, 'operand': operand['right']})
                }
            elif operand['type'] == NodeType.FORALL:
                # ¬∀x P(x) ≡ ∃x ¬P(x)
                return {
                    'type': NodeType.EXISTS,
                    'variable': operand['variable'],
                    'formula': self._move_negations_inward({'type': NodeType.NOT, 'operand': operand['formula']})
                }
            elif operand['type'] == NodeType.EXISTS:
                # ¬∃x P(x) ≡ ∀x ¬P(x)
                return {
                    'type': NodeType.FORALL,
                    'variable': operand['variable'],
                    'formula': self._move_negations_inward({'type': NodeType.NOT, 'operand': operand['formula']})
                }
            else:
                return ast
        elif ast['type'] in [NodeType.AND, NodeType.OR]:
            return {
                'type': ast['type'],
                'left': self._move_negations_inward(ast['left']),
                'right': self._move_negations_inward(ast['right'])
            }
        elif ast['type'] in [NodeType.FORALL, NodeType.EXISTS]:
            return {
                'type': ast['type'],
                'variable': ast['variable'],
                'formula': self._move_negations_inward(ast['formula'])
            }
        else:
            return ast
    
    def _skolemize(self, ast: dict, universals: List[str] = None) -> dict:
        """Replace existential quantifiers with Skolem functions"""
        if universals is None:
            universals = []
        
        if ast['type'] == NodeType.EXISTS:
            var = ast['variable']
            # Create Skolem function
            skolem_name = f"sk_{var}_{self.var_counter}"
            self.var_counter += 1
            
            if universals:
                # Skolem function depends on universal variables
                skolem_term = Term('func', skolem_name, [Term('var', v) for v in universals])
            else:
                # Skolem constant
                skolem_term = Term('const', skolem_name)
            
            # Substitute in the formula
            formula = self._substitute_in_ast(ast['formula'], var, skolem_term)
            return self._skolemize(formula, universals)
        elif ast['type'] == NodeType.FORALL:
            new_universals = universals + [ast['variable']]
            return {
                'type': NodeType.FORALL,
                'variable': ast['variable'],
                'formula': self._skolemize(ast['formula'], new_universals)
            }
        elif ast['type'] in [NodeType.AND, NodeType.OR]:
            return {
                'type': ast['type'],
                'left': self._skolemize(ast['left'], universals),
                'right': self._skolemize(ast['right'], universals)
            }
        elif ast['type'] == NodeType.NOT:
            return {
                'type': NodeType.NOT,
                'operand': self._skolemize(ast['operand'], universals)
            }
        else:
            return ast
    
    def _substitute_in_ast(self, ast: dict, var: str, term: Term) -> dict:
        """Substitute a variable in the AST"""
        if ast['type'] == NodeType.PREDICATE:
            new_terms = [t.substitute(var, term) for t in ast['terms']]
            return {'type': NodeType.PREDICATE, 'name': ast['name'], 'terms': new_terms}
        elif ast['type'] in [NodeType.AND, NodeType.OR]:
            return {
                'type': ast['type'],
                'left': self._substitute_in_ast(ast['left'], var, term),
                'right': self._substitute_in_ast(ast['right'], var, term)
            }
        elif ast['type'] == NodeType.NOT:
            return {
                'type': NodeType.NOT,
                'operand': self._substitute_in_ast(ast['operand'], var, term)
            }
        elif ast['type'] in [NodeType.FORALL, NodeType.EXISTS]:
            if ast['variable'] != var:
                return {
                    'type': ast['type'],
                    'variable': ast['variable'],
                    'formula': self._substitute_in_ast(ast['formula'], var, term)
                }
            return ast
        else:
            return ast
    
    def _drop_universal_quantifiers(self, ast: dict) -> dict:
        """Remove universal quantifiers (all variables are implicitly universal)"""
        if ast['type'] == NodeType.FORALL:
            return self._drop_universal_quantifiers(ast['formula'])
        elif ast['type'] in [NodeType.AND, NodeType.OR]:
            return {
                'type': ast['type'],
                'left': self._drop_universal_quantifiers(ast['left']),
                'right': self._drop_universal_quantifiers(ast['right'])
            }
        elif ast['type'] == NodeType.NOT:
            return {
                'type': NodeType.NOT,
                'operand': self._drop_universal_quantifiers(ast['operand'])
            }
        else:
            return ast
    
    def _distribute_or_over_and(self, ast: dict) -> dict:
        """Distribute OR over AND to get CNF"""
        if ast['type'] == NodeType.OR:
            left = self._distribute_or_over_and(ast['left'])
            right = self._distribute_or_over_and(ast['right'])
            
            # (A ∧ B) ∨ C ≡ (A ∨ C) ∧ (B ∨ C)
            if left['type'] == NodeType.AND:
                return {
                    'type': NodeType.AND,
                    'left': self._distribute_or_over_and({
                        'type': NodeType.OR,
                        'left': left['left'],
                        'right': right
                    }),
                    'right': self._distribute_or_over_and({
                        'type': NodeType.OR,
                        'left': left['right'],
                        'right': right
                    })
                }
            # C ∨ (A ∧ B) ≡ (C ∨ A) ∧ (C ∨ B)
            elif right['type'] == NodeType.AND:
                return {
                    'type': NodeType.AND,
                    'left': self._distribute_or_over_and({
                        'type': NodeType.OR,
                        'left': left,
                        'right': right['left']
                    }),
                    'right': self._distribute_or_over_and({
                        'type': NodeType.OR,
                        'left': left,
                        'right': right['right']
                    })
                }
            else:
                return {'type': NodeType.OR, 'left': left, 'right': right}
        elif ast['type'] == NodeType.AND:
            return {
                'type': NodeType.AND,
                'left': self._distribute_or_over_and(ast['left']),
                'right': self._distribute_or_over_and(ast['right'])
            }
        elif ast['type'] == NodeType.NOT:
            return {
                'type': NodeType.NOT,
                'operand': self._distribute_or_over_and(ast['operand'])
            }
        else:
            return ast
    
    def _to_clause_form(self, ast: dict) -> List[Clause]:
        """Convert CNF AST to list of clauses"""
        if ast['type'] == NodeType.AND:
            left_clauses = self._to_clause_form(ast['left'])
            right_clauses = self._to_clause_form(ast['right'])
            return left_clauses + right_clauses
        else:
            # Single clause
            literals = self._extract_literals(ast)
            return [Clause(literals)]
    
    def _extract_literals(self, ast: dict) -> List[Literal]:
        """Extract literals from a disjunction"""
        if ast['type'] == NodeType.OR:
            left_lits = self._extract_literals(ast['left'])
            right_lits = self._extract_literals(ast['right'])
            return left_lits + right_lits
        elif ast['type'] == NodeType.NOT:
            pred = ast['operand']
            return [Literal(pred['name'], pred['terms'], negated=True)]
        elif ast['type'] == NodeType.PREDICATE:
            return [Literal(ast['name'], ast['terms'], negated=False)]
        else:
            return []
