<div align="center">
  <img src="logo.png" alt="Hybrid Theorem Prover Logo" width="400"/>
  
  # Hybrid Theorem Prover

  Sophisticated automated theorem prover combining classical symbolic reasoning with heuristic optimization. Built with resolution-based inference (Robinson's algorithm) and multiple search strategies. Flagship "Automated Reasoning" project.
</div>

## Features

- **First-Order Logic Parser**: Parse complex FOL statements with quantifiers, predicates, and functions
- **Resolution-Based Proving**: Implements Robinson's resolution algorithm with CNF conversion
- **Heuristic Optimization**: Multiple search strategies for efficient proof search
  - Unit Preference
  - Size Weight
  - Breadth First Search
  - Set of Support
  - Hybrid (tries multiple strategies)
- **Unification Algorithm**: Complete unification with occurs check
- **Proof Explanation**: Human-readable proof traces with step-by-step reasoning
- **Web Interface**: Modern, responsive UI built with Next.js and TailwindCSS

### Technical Highlights
- Automatic CNF (Conjunctive Normal Form) conversion
- Skolemization for existential quantifiers
- Variable standardization to avoid conflicts
- Tautology elimination
- Comprehensive proof statistics


## Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+
- npm or yarn

### Backend Setup

```bash
cd theorem-prover/backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the Flask API server
python api.py
```

The backend will run on `http://localhost:5000`

### Frontend Setup

```bash
cd theorem-prover/frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will run on `http://localhost:3000`

## 📖 Usage

### Web Interface

1. Open `http://localhost:3000` in your browser
2. Enter axioms (knowledge base) in the axiom fields
3. Enter the hypothesis you want to prove
4. Select a proof strategy
5. Click "Prove" to run the theorem prover
6. View results, statistics, and detailed proof trace

### Syntax Guide

**Quantifiers:**
- `forall x` - Universal quantification (∀x)
- `exists x` - Existential quantification (∃x)

**Logical Operators:**
- `and` - Conjunction (∧)
- `or` - Disjunction (∨)
- `not` - Negation (¬)
- `implies` - Implication (→)
- `iff` - Biconditional (↔)

**Predicates & Terms:**
- `P(x)` - Predicate with variable
- `f(x, y)` - Function with arguments
- Uppercase letters start predicates/constants
- Lowercase letters start variables/functions

### Example Problems

#### 1. Socrates Mortality
```
Axioms:
- forall x (Human(x) implies Mortal(x))
- Human(Socrates)

Hypothesis: Mortal(Socrates)
```

#### 2. Transitivity
```
Axioms:
- forall x forall y forall z ((R(x, y) and R(y, z)) implies R(x, z))
- R(a, b)
- R(b, c)

Hypothesis: R(a, c)
```

#### 3. Animal Kingdom
```
Axioms:
- forall x (Dog(x) implies Animal(x))
- forall x (Animal(x) implies LivingThing(x))
- Dog(Rex)

Hypothesis: LivingThing(Rex)
```

## Technical Details

### Resolution Algorithm

The prover uses **resolution refutation**:

1. **Negate the hypothesis** - To prove H from KB, we prove KB ∧ ¬H is unsatisfiable
2. **Convert to CNF** - All formulas converted to Conjunctive Normal Form
3. **Apply resolution** - Repeatedly resolve clauses until:
   - Empty clause (□) is derived → **PROVED**
   - No new clauses can be generated → **INCONCLUSIVE**
   - Iteration limit reached → **TIMEOUT**

### CNF Conversion Pipeline

```
Input Formula
    ↓
Eliminate Implications (A→B ≡ ¬A∨B)
    ↓
Move Negations Inward (De Morgan's Laws)
    ↓
Skolemize (Replace ∃ with Skolem functions)
    ↓
Drop Universal Quantifiers
    ↓
Distribute OR over AND
    ↓
CNF Clauses
```

### Heuristic Strategies

**Unit Preference**: Prioritizes unit clauses (single literals) as they're more likely to resolve quickly.

**Size Weight**: Prefers smaller clauses to minimize search space.

**Breadth First**: Explores all clauses at current depth before going deeper.

**Set of Support**: Focuses on clauses derived from the negated hypothesis.

**Hybrid**: Tries all strategies and returns the best result.

## Performance Benchmarks

| Problem | Clauses Generated | Iterations | Time | Strategy |
|---------|------------------|------------|------|----------|
| Socrates | 5 | 3 | <1ms | Unit Preference |
| Transitivity | 8 | 5 | <1ms | Size Weight |
| Animal Kingdom | 7 | 4 | <1ms | Unit Preference |
| Parent Relations | 12 | 8 | 2ms | Hybrid |

## API Reference

### POST `/api/prove`

Prove a hypothesis from axioms.

**Request:**
```json
{
  "axioms": [
    "forall x (Human(x) implies Mortal(x))",
    "Human(Socrates)"
  ],
  "hypothesis": "Mortal(Socrates)",
  "strategy": "hybrid"
}
```

**Response:**
```json
{
  "proved": true,
  "message": "Proved: Hypothesis follows from axioms",
  "strategy": "unit_preference",
  "trace": "...",
  "statistics": {
    "iterations": 3,
    "clauses_generated": 5,
    "max_clause_size": 2,
    "heuristic_used": "unit_preference"
  },
  "steps": [...]
}
```

### POST `/api/parse`

Parse and validate a logic statement.

**Request:**
```json
{
  "statement": "forall x (Human(x) implies Mortal(x))"
}
```

**Response:**
```json
{
  "valid": true,
  "clauses": ["¬Human(x) ∨ Mortal(x)"],
  "message": "Statement parsed successfully"
}
```

### GET `/api/examples`

Get example problems.

### GET `/api/health`

Health check endpoint.

## Testing

### Testing the Parser

```python
from logic_parser import LogicParser

parser = LogicParser()
clauses = parser.parse("forall x (Human(x) implies Mortal(x))")
print(clauses)
```

### Testing the Inference Engine

```python
from inference_engine import InferenceEngine

engine = InferenceEngine(heuristic="unit_preference")
axioms = [
    "forall x (Human(x) implies Mortal(x))",
    "Human(Socrates)"
]
hypothesis = "Mortal(Socrates)"

proved, message, steps = engine.prove(axioms, hypothesis)
print(f"Proved: {proved}")
print(f"Message: {message}")
print(engine.get_proof_trace())
```

## References

- **Robinson, J.A.** (1965). "A Machine-Oriented Logic Based on the Resolution Principle"
- **Fitting, M.** (1996). "First-Order Logic and Automated Theorem Proving"

## Contributing

Contributions welcome! Areas of interest:

- Additional heuristics and search strategies
- Performance optimizations
- Natural language processing
- UI/UX improvements
- Test coverage
- Documentation

## License

MIT License - feel free to use this project for learning and research.

## Acknowledgments

Built with:
- Python & Flask for backend logic
- Next.js & React for frontend
- TailwindCSS for styling
- Lucide for beautiful icons

---

**Note**: This was built for learning purposes. For production use cases requiring high-performance or verified correctness, consider established provers like Coq, Isabelle, or Lean.
