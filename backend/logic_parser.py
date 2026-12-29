"""Strict first-order grammar and bounded conversion to clausal form."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class FormulaError(ValueError):
    def __init__(
        self, message: str, column: int | None = None, field: str | None = None
    ):
        super().__init__(message)
        self.column = column
        self.field = field


class SizeLimit(Exception):
    """Stop before allocating a large term, expansion or proof."""


@dataclass(frozen=True)
class Term:
    type: str  # var, func, const
    name: str
    args: tuple[Term, ...] = ()
    weight: int = field(init=False, compare=False, repr=False)
    depth: int = field(init=False, compare=False, repr=False)

    def __post_init__(self):
        weight = 1 + sum(arg.weight for arg in self.args)
        depth = 1 + max((arg.depth for arg in self.args), default=0)
        if weight > 256 or depth > 24:
            raise SizeLimit
        object.__setattr__(self, "args", tuple(self.args))
        object.__setattr__(self, "weight", weight)
        object.__setattr__(self, "depth", depth)

    def __str__(self):
        return (
            f"{self.name}({', '.join(map(str, self.args))})" if self.args else self.name
        )

    def get_variables(self) -> set[str]:
        if self.type == "var":
            return {self.name}
        return set().union(*(arg.get_variables() for arg in self.args))

    def replace(self, mapping: dict[str, Term]) -> Term:
        """Simultaneous substitution. In particular, renaming never cascades."""
        if self.type == "var":
            return mapping.get(self.name, self)
        if not self.args:
            return self
        return Term(
            self.type, self.name, tuple(arg.replace(mapping) for arg in self.args)
        )


@dataclass(frozen=True)
class Literal:
    predicate: str
    terms: tuple[Term, ...]
    negated: bool = False

    def __post_init__(self):
        object.__setattr__(self, "terms", tuple(self.terms))

    def __str__(self):
        if self.predicate == "=":
            op = "≠" if self.negated else "="
            return f"{self.terms[0]} {op} {self.terms[1]}"
        args = f"({', '.join(map(str, self.terms))})" if self.terms else ""
        return ("¬" if self.negated else "") + self.predicate + args

    def negate(self) -> Literal:
        return Literal(self.predicate, self.terms, not self.negated)

    def get_variables(self) -> set[str]:
        return set().union(*(term.get_variables() for term in self.terms))

    def substitute(self, mapping: dict[str, Term]) -> Literal:
        return Literal(
            self.predicate,
            tuple(term.replace(mapping) for term in self.terms),
            self.negated,
        )


@dataclass(frozen=True)
class Clause:
    literals: tuple[Literal, ...]

    def __post_init__(self):
        unique = tuple(dict.fromkeys(self.literals))
        if len(unique) > 32 or sum(t.weight for lit in unique for t in lit.terms) > 512:
            raise SizeLimit
        object.__setattr__(self, "literals", unique)

    def __str__(self):
        return " ∨ ".join(map(str, self.literals)) or "□"

    def __hash__(self):
        return hash(frozenset(self.literals))

    def __eq__(self, other):
        return isinstance(other, Clause) and frozenset(self.literals) == frozenset(
            other.literals
        )

    def is_empty(self) -> bool:
        return not self.literals

    def tautological(self) -> bool:
        literals = set(self.literals)
        return any(lit.negate() in literals for lit in literals)

    def get_variables(self) -> set[str]:
        return set().union(*(lit.get_variables() for lit in self.literals))

    def substitute(self, mapping: dict[str, Term]) -> Clause:
        return Clause(tuple(lit.substitute(mapping) for lit in self.literals))


# Tokenize left-to-right without skipping unknown input. Offsets refer to the
# original spelling, including one-character Unicode operators.
ALIASES = {
    "∀": "forall",
    "∃": "exists",
    "∧": "and",
    "∨": "or",
    "¬": "not",
    "≠": "!=",
    "→": "implies",
    "⊃": "implies",
    "->": "implies",
    "↔": "iff",
    "<->": "iff",
    "⊤": "true",
    "⊥": "false",
}
TOKEN = re.compile(r"\s+|[A-Za-z][A-Za-z0-9_]*|<->|->|!=|.", re.DOTALL)
PRECEDENCE = {"iff": 1, "implies": 2, "or": 3, "and": 4}
KEYWORDS = set(ALIASES.values())


class Grammar:
    def __init__(self, text: str):
        if not isinstance(text, str) or not text.strip():
            raise FormulaError("Enter a formula.", 1)
        if len(text) > 2048:
            raise FormulaError("Use at most 2,048 characters per formula.")
        self.tokens = []
        for match in TOKEN.finditer(text):
            raw = match[0]
            if not raw.isspace():
                self.tokens.append((ALIASES.get(raw, raw), match.start() + 1))
        if len(self.tokens) > 256:
            raise FormulaError("Use at most 256 tokens per formula.")
        self.tokens.append(("", len(text) + 1))
        self.pos = 0
        self.free: set[str] = set()
        self.bound: list[str] = []
        self.arities: dict[str, int] = {}
        self.constants: set[str] = set()

    @property
    def token(self):
        return self.tokens[self.pos][0]

    def error(self, message):
        raise FormulaError(message, self.tokens[self.pos][1])

    def take(self):
        value = self.token
        self.pos += 1
        return value

    def accept(self, value):
        if self.token == value:
            self.take()
            return True
        return False

    def close(self):
        if not self.accept(")"):
            self.error("Expected a closing parenthesis.")

    def parse(self):
        node = self.formula()
        if self.token:
            self.error(
                f"Unexpected {self.token!r}. Check the operator and parentheses."
            )
        # Universal closure must precede negating a goal. Negating a free x
        # directly would turn 'prove for every x' into 'prove for some x'.
        for name in sorted(self.free, reverse=True):
            node = ("forall", name, node)
        return node

    def formula(self, minimum=1):
        left = self.prefix()
        while PRECEDENCE.get(self.token, 0) >= minimum:
            op = self.take()
            # Only implication associates to the right.
            right = self.formula(PRECEDENCE[op] + (op != "implies"))
            left = (op, left, right)
        return left

    def prefix(self):
        if self.accept("not"):
            return ("not", self.prefix())
        if self.accept("("):
            node = self.formula()
            self.close()
            return node
        if self.token in ("forall", "exists"):
            op = self.take()
            if (
                not re.fullmatch("[a-z][a-zA-Z0-9_]*", self.token)
                or self.token in KEYWORDS
            ):
                self.error("Expected a lowercase variable after the quantifier.")
            name = self.take()
            self.bound.append(name)
            self.accept(".")
            body = self.formula()
            self.bound.pop()
            return (op, name, body)
        if self.token in ("true", "false"):
            return (self.take(),)
        # At formula level a bare uppercase name can be either a proposition
        # or the left-hand constant in an identity. Look ahead before recording
        # any predicate arity. Lowercase terms can only start an identity.
        if self.token[:1].islower() or (
            self.token[:1].isupper() and self.tokens[self.pos + 1][0] in ("=", "!=")
        ):
            left = self.term()
            if self.token not in ("=", "!="):
                self.error("Expected = or != after the term.")
            unequal = self.take() == "!="
            atom = ("atom", Literal("=", (left, self.term())))
            return ("not", atom) if unequal else atom
        if not re.fullmatch("[A-Z][a-zA-Z0-9_]*", self.token):
            self.error(
                "Expected an uppercase predicate, quantifier or parenthesized formula."
            )
        name = self.take()
        return ("atom", Literal(name, self.arguments(name, "predicate")))

    def arguments(self, name, kind):
        args = []
        if self.accept("("):
            if kind == "constant":
                self.error("Function names start with a lowercase letter.")
            args.append(self.term())
            while self.accept(","):
                args.append(self.term())
            self.close()
        if kind != "constant" and self.arities.setdefault(name, len(args)) != len(args):
            self.error(f"Use the same number of arguments for {name} throughout.")
        return tuple(args)

    def term(self):
        if (
            not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", self.token)
            or self.token in KEYWORDS
        ):
            self.error("Expected a variable, constant or function argument.")
        name = self.take()
        if name[0].isupper():
            self.constants.add(name)
            return Term("const", name, self.arguments(name, "constant"))
        if self.token == "(":
            return Term("func", name, self.arguments(name, "function"))
        if name not in self.bound:
            self.free.add(name)
        return Term("var", name)


class LogicParser:
    """Use a fresh instance per problem so Skolem symbols never alias."""

    def __init__(self):
        self.skolems = 0

    def parse(self, statement: str, *, negate=False) -> list[Clause]:
        return self.convert(Grammar(statement).parse(), negate)

    def convert(self, formula: tuple, negate: bool = False) -> list[Clause]:
        self.used_names: set[str] = set()
        self.budget = 4096
        return self._cnf(formula, negate, {}, ())

    def _cnf(self, node, negated, env, universals) -> list[Clause]:
        """Convert under a polarity, allocating fresh binders at each visit.

        This fuses implication elimination, NNF and Skolemization. In an iff,
        both copies of a quantified operand need their own fresh symbols.
        """
        self.budget -= 1
        if self.budget < 0:
            raise SizeLimit
        op = node[0]
        if op == "atom":
            atom = node[1].substitute(env)
            return [Clause((atom.negate() if negated else atom,))]
        if op in ("true", "false"):
            return [] if (op == "true") != negated else [Clause(())]
        if op == "not":
            return self._cnf(node[1], not negated, env, universals)
        if op in ("forall", "exists"):
            _, name, body = node
            if (op == "forall") != negated:
                fresh = name
                while fresh in self.used_names:
                    fresh += "′"
                self.used_names.add(fresh)
                value = Term("var", fresh)
                universals = (*universals, value)
            else:
                self.skolems += 1
                # '$' cannot occur in a user identifier.
                value = Term(
                    "func" if universals else "const", f"$s{self.skolems}", universals
                )
            return self._cnf(body, negated, {**env, name: value}, universals)

        def part(index, sign):
            return self._cnf(node[index], sign, env, universals)

        if op == "iff":
            # A ↔ B = (¬A ∨ B) ∧ (A ∨ ¬B). Negating flips B's polarity.
            first = self._join(part(1, True), part(2, negated), False)
            second = self._join(part(1, False), part(2, not negated), False)
            return self._join(first, second, True)
        left = part(1, negated != (op == "implies"))
        right = part(2, negated)
        return self._join(left, right, (op == "and") != negated)

    def _join(self, left, right, conjunction):
        count = len(left) + len(right) if conjunction else len(left) * len(right)
        self.budget -= count
        if self.budget < 0 or count > 128:
            raise SizeLimit
        if conjunction:
            return left + right
        merged = (Clause(a.literals + b.literals) for a in left for b in right)
        return [clause for clause in merged if not clause.tautological()]
