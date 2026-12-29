"""Local Flask API for the resolution workbench."""

import json
import os
from pathlib import Path

from flask import Flask, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from counterexample import check_result
from inference_engine import MAX_ITERATIONS, HybridProver, InferenceEngine
from logic_parser import FormulaError, LogicParser, SizeLimit
from verify_model import evaluate_model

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
    check = data.get("counterexamples", False)
    if type(check) is not bool:
        raise FormulaError("Use true or false.", field="counterexamples")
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
    return jsonify(check_result(result, axioms, hypothesis) if check else result)


@app.post("/api/evaluate")
def evaluate():
    data = payload()
    values = evaluate_model(
        data.get("axioms"), data.get("hypothesis"), data.get("model")
    )
    if values is None:
        return jsonify(
            status="invalid", error="Invalid model or evaluation limit reached."
        ), 400
    return jsonify(axioms=values[:-1], hypothesis=values[-1])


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


EXAMPLES = json.loads(
    (Path(__file__).resolve().parent.parent / "examples.json").read_text(
        encoding="utf-8"
    )
)


@app.get("/api/examples")
def get_examples():
    return jsonify(examples=EXAMPLES)


@app.get("/api/health")
def health():
    return jsonify(status="healthy", service="theorem-prover")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
