"""First-order unification with an occurs check and composed bindings."""

from logic_parser import Literal, Term


class Unification:
    @staticmethod
    def unify(term1: Term, term2: Term, substitutions: dict[str, Term] | None = None):
        """Return an idempotent substitution or None if no unifier exists."""
        mapping = dict(substitutions or {})
        pending = [(term1, term2)]
        while pending:
            a, b = pending.pop()
            a, b = a.replace(mapping), b.replace(mapping)
            if a == b:
                continue
            if b.type == "var" and a.type != "var":
                a, b = b, a
            if a.type == "var":
                if a.name in b.get_variables():
                    return None
                binding = {a.name: b}
                mapping = {
                    name: term.replace(binding) for name, term in mapping.items()
                }
                mapping.update(binding)
            elif (
                a.type == b.type == "func"
                and a.name == b.name
                and len(a.args) == len(b.args)
            ):
                pending.extend(zip(a.args, b.args))
            else:
                return None
        return mapping

    @staticmethod
    def unify_literals(left: Literal, right: Literal):
        if (
            left.negated == right.negated
            or left.predicate != right.predicate
            or len(left.terms) != len(right.terms)
        ):
            return None
        mapping = {}
        for a, b in zip(left.terms, right.terms):
            mapping = Unification.unify(a, b, mapping)
            if mapping is None:
                return None
        return mapping

    @staticmethod
    def standardize_apart(first, second):
        """Rename only colliding variables, including those inside functions."""
        left = set().union(*(lit.get_variables() for lit in first))
        right = set().union(*(lit.get_variables() for lit in second))
        used = left | right
        renaming = {}
        for name in sorted(left & right):
            fresh = name + "′"
            while fresh in used:
                fresh += "′"
            used.add(fresh)
            renaming[name] = Term("var", fresh)
        return first, tuple(lit.substitute(renaming) for lit in second), renaming
