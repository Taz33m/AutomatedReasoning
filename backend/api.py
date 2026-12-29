"""Local Flask API for the resolution workbench."""

import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from inference_engine import MAX_ITERATIONS, HybridProver, InferenceEngine
from logic_parser import FormulaError, LogicParser, SizeLimit

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 96 * 1024


@app.errorhandler(FormulaError)
def invalid(error):
    return jsonify(
        status="invalid",
        valid=False,
        error=str(error),
        field=error.field,
        column=error.column,
    ), 400


@app.errorhandler(RequestEntityTooLarge)
def too_large(_error):
    return jsonify(status="invalid", valid=False, error="Send at most 96 KiB."), 413


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise FormulaError("Send a JSON object.")
    return data


@app.post("/api/prove")
def prove():
    data = payload()
    axioms = data.get("axioms")
    hypothesis = data.get("hypothesis")
    strategy = data.get("strategy", "hybrid")
    limit = data.get("max_iterations", MAX_ITERATIONS)
    if type(limit) is not int or not 1 <= limit <= MAX_ITERATIONS:
        raise FormulaError(
            f"Use an iteration limit from 1 to {MAX_ITERATIONS}.",
            field="max_iterations",
        )
    if strategy == "hybrid":
        result = HybridProver().prove(axioms, hypothesis, limit)
    else:
        engine = InferenceEngine(strategy)
        engine.max_iterations = limit
        engine.prove(axioms, hypothesis)
        result = engine.result()
    result["steps"] = [step.as_dict() for step in result["steps"]]
    return jsonify(result)


@app.post("/api/parse")
def parse_statement():
    try:
        clauses = LogicParser().parse(payload().get("statement"))
    except SizeLimit:
        return jsonify(
            status="unknown",
            reason="size_limit",
            error="This formula is too large to convert to clauses.",
        ), 422
    return jsonify(
        valid=True,
        clauses=list(map(str, clauses)),
        message="Statement parsed successfully",
    )


@app.get("/api/examples")
def get_examples():
    return jsonify(
        examples=[
            {
                "name": "Socrates",
                "description": "Apply a universal rule to an individual.",
                "axioms": [
                    "forall x (Human(x) implies Mortal(x))",
                    "Human(Socrates)",
                ],
                "hypothesis": "Mortal(Socrates)",
            },
            {
                "name": "Transitivity",
                "description": "Follow a relation across two links.",
                "axioms": [
                    "forall x forall y forall z ((R(x, y) and R(y, z)) implies R(x, z))",
                    "R(A, B)",
                    "R(B, C)",
                ],
                "hypothesis": "R(A, C)",
            },
            {
                "name": "Animal kingdom",
                "description": "Chain two classification rules.",
                "axioms": [
                    "forall x (Dog(x) implies Animal(x))",
                    "forall x (Animal(x) implies LivingThing(x))",
                    "Dog(Rex)",
                ],
                "hypothesis": "LivingThing(Rex)",
            },
            {
                "name": "Family tree",
                "description": "Infer ancestry from parenthood.",
                "axioms": [
                    "forall x forall y (Parent(x, y) implies Ancestor(x, y))",
                    "forall x forall y forall z ((Ancestor(x, y) and Ancestor(y, z)) implies Ancestor(x, z))",
                    "Parent(Alice, Bob)",
                    "Parent(Bob, Charlie)",
                ],
                "hypothesis": "Ancestor(Alice, Charlie)",
            },
            {
                "name": "Number classes",
                "description": "Trace inclusion from even integers to reals.",
                "axioms": [
                    "forall x (Even(x) implies Integer(x))",
                    "forall x (Integer(x) implies Real(x))",
                    "Even(Four)",
                ],
                "hypothesis": "Real(Four)",
            },
            {
                "name": "Existential witness",
                "description": "Use a function to witness an existential claim.",
                "axioms": ["forall x Knows(x, mentor(x))"],
                "hypothesis": "forall x exists y Knows(x, y)",
            },
            {
                "name": "Missing premise",
                "description": "See what happens when the search cannot close.",
                "axioms": ["forall x (Dog(x) implies Mammal(x))", "Mammal(Rex)"],
                "hypothesis": "Dog(Rex)",
            },
            {
                "name": "Conflicting axioms",
                "description": "Inspect a proof that never uses the hypothesis.",
                "axioms": ["Open(Door)", "not Open(Door)"],
                "hypothesis": "Raining",
            },
        ]
    )


@app.get("/api/health")
def health():
    return jsonify(status="healthy", service="theorem-prover")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
