"""Replay ground resolution certificates from {axioms, hypothesis, steps} on stdin.

Trust inputs() for parsing, clausification, Skolemization and identity rules,
and the immutable term and clause operations in logic_parser. Rebuild each
consequence from earlier clauses without running search or unification.
This checks only ground proofs, including explicit instances of input clauses.
"""

import json
import re
import sys

from logic_parser import Clause, SizeLimit, Term

MAX_STEPS = 8192
MAX_BYTES = 16 * 1024 * 1024
FIELDS = {
    "clause",
    "operation",
    "parent1",
    "parent2",
    "substitutions",
    "renaming",
    "pivots",
    "resolved_pivots",
    "axiom_index",
    "source",
}
SYMBOL = re.compile(r"[A-Za-z][A-Za-z0-9_]*|\$(?:s[0-9]+|d)")


def _signature(seeds):
    """Only term symbols in the full set of inputs can occur in a binding."""
    arities = {}

    def visit(term):
        if term.type != "var":
            arities[term.name] = len(term.args)
            for child in term.args:
                visit(child)

    for seed in seeds:
        for literal in seed.clause.literals:
            for term in literal.terms:
                visit(term)
    if 0 not in arities.values():
        arities["$d"] = 0
    return arities


def _ground_term(text, arities):
    """Parse one complete term, including internal Skolem names."""
    pos = 0
    remaining = 256

    def take(token):
        nonlocal pos
        if not text.startswith(token, pos):
            raise ValueError("Missing delimiter")
        pos += len(token)

    def parse(depth):
        nonlocal pos, remaining
        remaining -= 1
        if remaining < 0 or depth > 24:
            raise SizeLimit
        match = SYMBOL.match(text, pos)
        if not match:
            raise ValueError("Missing term")
        name, pos = match[0], match.end()
        arity = arities[name]
        if not arity:
            return Term("const", name)
        take("(")
        args = [parse(depth + 1)]
        for _ in range(arity - 1):
            take(",")
            if text.startswith(" ", pos):
                pos += 1
            args.append(parse(depth + 1))
        take(")")
        return Term("func", name, tuple(args))

    term = parse(1)
    if pos != len(text):
        raise ValueError("Trailing input")
    return term


def _resolvent(first, second, pivots):
    if first.get_variables() or second.get_variables():
        raise ValueError("Resolution needs ground parents")
    left = next((lit for lit in first.literals if str(lit) == pivots[0]), None)
    if left is None:
        raise ValueError("Missing first pivot")
    right = left.negate()
    if str(right) != pivots[1] or right not in second.literals:
        raise ValueError("Missing opposite pivot")
    return Clause(
        tuple(lit for lit in first.literals if lit != left)
        + tuple(lit for lit in second.literals if lit != right)
    )


def _replay(seeds, steps):
    leaves = {
        (s.operation, s.axiom_index, s.source, str(s.clause)): s.clause for s in seeds
    }
    arities = _signature(seeds)
    clauses, used = [], set()
    remaining = MAX_BYTES
    for i, step in enumerate(steps):
        if type(step) is not dict or step.keys() != FIELDS:
            return False
        op, text = step["operation"], step["clause"]
        index, source = step["axiom_index"], step["source"]
        first, second = step["parent1"], step["parent2"]
        bindings, pivots = step["substitutions"], step["pivots"]
        if (
            type(text) is not str
            or type(bindings) is not dict
            or step["renaming"] != {}
            or (index is not None and type(index) is not int)
            or type(pivots) not in (list, tuple)
            or type(step["resolved_pivots"]) not in (list, tuple)
            or len(pivots) != (2 if op == "resolution" else 0)
            or len(step["resolved_pivots"]) != len(pivots)
            or tuple(pivots) != tuple(step["resolved_pivots"])
        ):
            return False
        remaining -= len(text)
        for parent in (first, second):
            if parent is not None:
                if type(parent) is not int or not 0 <= parent < i:
                    return False
                used.add(parent)
                remaining -= len(steps[parent]["clause"])
        if remaining < 0:
            raise SizeLimit

        if op in ("axiom", "identity", "negated_goal"):
            if first is not None or second is not None or bindings:
                return False
            clause = leaves[op, index, source, text]
        elif index is not None or source is not None or first is None:
            return False
        elif op == "instance":
            parent = clauses[first]
            if (
                second is not None
                or steps[first]["parent1"] is not None
                or not bindings
                or bindings.keys() != parent.get_variables()
            ):
                return False
            for value in bindings.values():
                if type(value) is not str:
                    return False
                remaining -= len(value)
            if remaining < 0:
                raise SizeLimit
            clause = parent.substitute(
                {k: _ground_term(v, arities) for k, v in bindings.items()}
            )
        elif op == "resolution" and second is not None and not bindings:
            clause = _resolvent(clauses[first], clauses[second], pivots)
        else:
            return False
        if str(clause) != text:
            return False
        clauses.append(clause)

    # Backward references make every used line an ancestor if only □ is unused.
    return clauses[-1].is_empty() and len(used) == len(steps) - 1


def verify_ground(axioms: list[str], hypothesis: str, steps: list[dict]) -> bool:
    """Accept a complete ground refutation in native or JSON ProofStep format."""
    from inference_engine import inputs

    if type(steps) is not list or not 1 <= len(steps) <= MAX_STEPS:
        return False
    try:
        return _replay(inputs(axioms, hypothesis), steps)
    except (KeyError, TypeError, ValueError, SizeLimit, RecursionError):
        return False


def _unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise SizeLimit
        data = json.loads(raw, object_pairs_hook=_unique_keys)
        if (
            type(data) is dict
            and data.keys() == {"axioms", "hypothesis", "steps"}
            and verify_ground(**data)
        ):
            print("Verified ground proof.")
            return 0
    except (ValueError, SizeLimit, RecursionError):
        pass
    print("Ground proof did not verify.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
