"""Independently check concrete witnesses and lower bounds for the held cases."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from oracle import TOKEN, Problem, z3


def graph(edges, **extra):
    return dict(Edge=lambda x, y: (x, y) in edges or (y, x) in edges, **extra)


def cycle(n):
    return [(x, (x + 1) % n) for x in range(n)]


def lattice(top):
    def meet(x, y):
        if x == y or y == top:
            return x
        return y if x == top else 0

    def join(x, y):
        if x == y or y == 0:
            return x
        return y if x == 0 else top

    return {"meet": meet, "join": join}


def seating():
    people = ["Adam", "Beth", "Carlos", "Dan", "Elise"]
    order = ["First", "Second", "Third", "Fourth", "Fifth"]
    r = [3, 2, 4, 1, 0]
    return {
        **dict(zip(people, range(5))),
        **dict(zip(order, [2, 1, 4, 0, 3])),
        "right": lambda x: r[x],
        "Beside": lambda x, y: r[x] == y or r[y] == x,
    }


def witness(name):
    if name.startswith("independent-"):
        return 4, graph([(0, 2), (1, 2), (2, 3)], Chosen=lambda x: x < 2)
    if name.startswith("bipartite-"):
        n = 4 if name == "bipartite-triangle" else 6
        return n, graph(cycle(n), Left=lambda x: x % 2 == 0)
    if name.startswith("linkage-"):
        return 5, graph([(0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (3, 4)])
    if name.startswith("party-"):
        n = int(name[-1])
        return n, graph(cycle(n))
    if name == "representative-test":
        return 4, {"Same": lambda x, y: x // 2 == y // 2, "pick": lambda x: x - x % 2}
    if name == "class-rows":
        return 4, {"Member": lambda x, y: x // 2 != y // 2}
    if name.startswith("dance-"):
        table = {"turn": lambda x: (x + 1) % 6, "Front": lambda x: x % 2 == 0}
        if name == "dance-reverse":
            table["back"] = lambda x: (x - 1) % 6
        return 6, table
    if name.startswith("lattice-"):
        n = 4 if name == "lattice-order" else 5
        return n, lattice(n - 1)
    if name.startswith("seating-"):
        return 5, seating()
    raise ValueError(name)


def evaluate(expr, n, table):
    if z3.is_quantifier(expr):
        body = evaluate(expr.body(), n, table)
        assert expr.num_vars() == 1
        combine = all if expr.is_forall() else any
        return lambda env: combine(body((v,) + env) for v in range(n))
    if z3.is_var(expr):
        i = z3.get_var_index(expr)
        return lambda env: env[i]
    symbol = str(expr.decl().name())
    if symbol.startswith("const:"):
        return lambda env: table[symbol[6:]]
    operators = {
        "and": lambda *args: all(args),
        "or": lambda *args: any(args),
        "not": lambda x: not x,
        "=>": lambda a, b: (not a) or b,
        "=": lambda a, b: a == b,
        "distinct": lambda a, b: a != b,
    }
    op = operators.get(symbol) or table[symbol.split(":", 1)[1]]
    args = [evaluate(c, n, table) for c in expr.children()]
    return lambda env: op(*(arg(env) for arg in args))


def audit():
    rows = json.loads(Path(__file__).with_name("held.json").read_text(encoding="utf-8"))
    assert len(rows) == len({row["id"] for row in rows}) == 16
    for row in rows:
        n, table = witness(row["id"])
        problem = Problem()
        values = []
        for formula in [*row["axioms"], row["hypothesis"]]:
            assert len(formula) <= 2048 and len(TOKEN.findall(formula)) <= 256
            expr = problem.parse(formula)
            assert not problem.free
            values.append(evaluate(expr, n, table)(()))
        assert all(values[:-1]) and values[-1] == (row["expected"] == "proved")
        cells = sum(n ** f.arity() for f in problem.symbols.values())
        cells += sum(not callable(value) for value in table.values())
        assert cells <= 128
        print(row["id"], n, cells, values[-1])
    smaller(rows)


def smaller(rows):
    for row in rows:
        size, _ = witness(row["id"])
        problem = Problem()
        formulas = [problem.parse(a) for a in row["axioms"]]
        if row["expected"] == "counterexample":
            formulas.append(z3.Not(problem.parse(row["hypothesis"])))
        for n in range(1, size):
            key = row["id"] + "_" + str(n)
            domain, values = z3.EnumSort(key, [key + "_" + str(i) for i in range(n)])

            check_smaller(formulas, domain, values, key)
        print(row["id"], "smaller sizes excluded")


def check_smaller(formulas, domain, values, key):
    def expand(expr, env=(), leading=True):
        if z3.is_quantifier(expr):
            if leading and expr.is_exists():
                return expand(expr.body(), (z3.FreshConst(domain),) + env)
            op = z3.And if expr.is_forall() else z3.Or
            return op(*[expand(expr.body(), (v,) + env, False) for v in values])
        if z3.is_var(expr):
            return env[z3.get_var_index(expr)]
        name = str(expr.decl().name())
        if expr.decl().kind() == z3.Z3_OP_UNINTERPRETED:
            result = z3.BoolSort() if z3.is_bool(expr) else domain
            op = z3.Function(name, *([domain] * expr.num_args()), result)
        else:
            op = {"=": lambda a, b: a == b, "distinct": z3.Distinct}.get(
                name, expr.decl()
            )
        return op(*(expand(c, env, False) for c in expr.children()))

    solver = z3.Solver()
    solver.set(timeout=5000)
    solver.add(*[expand(expr) for expr in formulas])
    assert solver.check() == z3.unsat, (key, solver.reason_unknown())


if __name__ == "__main__":
    audit()
