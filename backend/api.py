"""
Flask API for the Theorem Prover
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from inference_engine import InferenceEngine, HybridProver
import traceback

app = Flask(__name__)
CORS(app)


@app.route('/api/prove', methods=['POST'])
def prove():
    """
    Endpoint to prove a hypothesis from axioms
    
    Request body:
    {
        "axioms": ["axiom1", "axiom2", ...],
        "hypothesis": "hypothesis_statement",
        "strategy": "unit_preference" | "size_weight" | "breadth_first" | "set_of_support" | "hybrid"
    }
    """
    try:
        data = request.json
        axioms = data.get('axioms', [])
        hypothesis = data.get('hypothesis', '')
        strategy = data.get('strategy', 'hybrid')
        
        if not axioms or not hypothesis:
            return jsonify({
                "error": "Both axioms and hypothesis are required"
            }), 400
        
        if strategy == 'hybrid':
            # Use hybrid prover
            prover = HybridProver()
            result = prover.prove(axioms, hypothesis)
            
            return jsonify({
                "proved": result["proved"],
                "message": result["message"],
                "strategy": result["strategy"],
                "trace": result["trace"],
                "statistics": result["statistics"],
                "steps": [
                    {
                        "clause": str(step.clause),
                        "operation": step.operation,
                        "parent1": step.parent1_idx,
                        "parent2": step.parent2_idx,
                        "substitutions": {k: str(v) for k, v in step.substitutions.items()}
                    }
                    for step in result["steps"]
                ]
            })
        else:
            # Use single strategy
            engine = InferenceEngine(heuristic=strategy)
            proved, message, steps = engine.prove(axioms, hypothesis)
            
            return jsonify({
                "proved": proved,
                "message": message,
                "strategy": strategy,
                "trace": engine.get_proof_trace(),
                "statistics": engine.get_statistics(),
                "steps": [
                    {
                        "clause": str(step.clause),
                        "operation": step.operation,
                        "parent1": step.parent1_idx,
                        "parent2": step.parent2_idx,
                        "substitutions": {k: str(v) for k, v in step.substitutions.items()}
                    }
                    for step in steps
                ]
            })
    
    except Exception as e:
        return jsonify({
            "error": str(e),
            "traceback": traceback.format_exc()
        }), 500


@app.route('/api/parse', methods=['POST'])
def parse_statement():
    """
    Endpoint to parse and validate a logic statement
    
    Request body:
    {
        "statement": "forall x (Human(x) implies Mortal(x))"
    }
    """
    try:
        data = request.json
        statement = data.get('statement', '')
        
        if not statement:
            return jsonify({"error": "Statement is required"}), 400
        
        from logic_parser import LogicParser
        parser = LogicParser()
        clauses = parser.parse(statement)
        
        if isinstance(clauses, list):
            clauses_str = [str(c) for c in clauses]
        else:
            clauses_str = [str(clauses)]
        
        return jsonify({
            "valid": True,
            "clauses": clauses_str,
            "message": "Statement parsed successfully"
        })
    
    except Exception as e:
        return jsonify({
            "valid": False,
            "error": str(e),
            "message": "Failed to parse statement"
        }), 400


@app.route('/api/examples', methods=['GET'])
def get_examples():
    """Get example problems"""
    examples = [
        {
            "name": "Socrates Mortality",
            "description": "Classic syllogism",
            "axioms": [
                "forall x (Human(x) implies Mortal(x))",
                "Human(Socrates)"
            ],
            "hypothesis": "Mortal(Socrates)"
        },
        {
            "name": "Transitivity",
            "description": "Transitive property",
            "axioms": [
                "forall x forall y forall z ((R(x, y) and R(y, z)) implies R(x, z))",
                "R(a, b)",
                "R(b, c)"
            ],
            "hypothesis": "R(a, c)"
        },
        {
            "name": "Animal Kingdom",
            "description": "Hierarchical classification",
            "axioms": [
                "forall x (Dog(x) implies Animal(x))",
                "forall x (Animal(x) implies LivingThing(x))",
                "Dog(Rex)"
            ],
            "hypothesis": "LivingThing(Rex)"
        },
        {
            "name": "Parent Relationship",
            "description": "Family relationships",
            "axioms": [
                "forall x forall y (Parent(x, y) implies Ancestor(x, y))",
                "forall x forall y forall z ((Ancestor(x, y) and Ancestor(y, z)) implies Ancestor(x, z))",
                "Parent(Alice, Bob)",
                "Parent(Bob, Charlie)"
            ],
            "hypothesis": "Ancestor(Alice, Charlie)"
        },
        {
            "name": "Mathematical Property",
            "description": "Even number properties",
            "axioms": [
                "forall x (Even(x) implies Integer(x))",
                "forall x (Integer(x) implies Real(x))",
                "Even(four)"
            ],
            "hypothesis": "Real(four)"
        }
    ]
    
    return jsonify({"examples": examples})


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "theorem-prover"})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
