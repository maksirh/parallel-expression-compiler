import pytest

from parser.parser import analyze
from tree.builder import build_tree
from tree.balance import balance
from tree.evaluate import equivalent
from tree.nary import to_nary, to_node
from sim.config import Config
from sim.vliw import simulate
from transforms.commutative import swap_step
from optimize.candidates import evaluate_all, optimal, collect_forms, BOTH
from tree.node import canonical
from optimize.score import original_t1, sort_key
from optimize.search import search
from optimize.table import solve


def tree(expr):
    tokens, errors = analyze(expr)
    assert not errors, errors
    return build_tree(tokens)


EXPRS = [
    "a*b+a*c+a*d+a*e", "a*b*c+a*b*d", "x*(a+b)+y*(a+b)", "a*b+c*d+e/f+g/h", "a-b-c-d",
    "a/b/c/d", "a*b+a*c-d", "sin(a*b+a*c)*d", "-a*b+a*c", "a+b+c+d+e",
    "(a+b)*(c+d)", "a/c+b/c+d", "log(a*b+a*c, 2)",
]
SMALL = ["a*b+a*c", "a*b*c+a*b*d", "x*(a+b)+y*(a+b)", "a-b-c-d", "a/c+b/c"]


@pytest.mark.parametrize("expr", EXPRS)
def test_optimum_not_worse_than_lab2(expr):
    t = tree(expr)
    rows = evaluate_all(t, Config())[0]
    assert rows[0].tp <= simulate(balance(t), Config()).total_time


@pytest.mark.parametrize("expr", EXPRS)
def test_all_candidates_equivalent(expr):
    t = tree(expr)
    assert all(equivalent(t, f) for _, f in collect_forms(t))
    assert all(equivalent(t, r.tree) for r in evaluate_all(t, Config())[0])


@pytest.mark.parametrize("expr", EXPRS)
def test_no_duplicates_and_sorted(expr):
    rows = evaluate_all(tree(expr), Config())[0]
    keys = [(canonical(r.tree), r.tp, r.words) for r in rows]
    assert len(keys) == len(set(keys))
    assert rows[0].tp == min(r.tp for r in rows)
    assert [sort_key(r) for r in rows] == sorted(sort_key(r) for r in rows)


def test_ties_prefer_fewer_operations():
    rows = evaluate_all(tree("a*b+a*c+a*d+a*e"), Config())[0]
    best = optimal(rows)
    assert all(r.tp == rows[0].tp for r in best)
    assert rows[0].ops == min(r.ops for r in best)


@pytest.mark.parametrize("expr", EXPRS)
def test_k_star(expr):
    t = tree(expr)
    t1 = original_t1(t, Config())
    for r in evaluate_all(t, Config())[0]:
        assert r.k_star == pytest.approx(t1 / r.tp)
        assert r.e_star == pytest.approx(r.k_star / 2)


@pytest.mark.parametrize("t_mem, tp", [(1, 16), (0, 4)])
def test_plan_example(t_mem, tp):
    best = evaluate_all(tree("a*b+a*c+a*d+a*e"), Config(t_mem=t_mem))[0][0]
    assert best.tp == tp and best.ops == 4
    assert best.tree.to_expr() == "(a * ((b + c) + (d + e)))"


def test_k_star_can_exceed_processors():
    best = evaluate_all(tree("a*b+a*c+a*d+a*e"), Config(t_mem=0))[0][0]
    assert best.k_star > 2 and best.k < 2


@pytest.mark.parametrize("expr", EXPRS)
def test_search_not_worse_than_start(expr):
    t = tree(expr)
    result = search(t, Config())
    assert result.best.tp <= result.steps[0].best.tp
    assert equivalent(t, result.best.tree)


@pytest.mark.parametrize("expr", SMALL)
def test_search_matches_full_enumeration(expr):
    t = tree(expr)
    assert search(t, Config()).best.tp == evaluate_all(t, Config())[0][0].tp


def test_search_evaluates_fewer_forms():
    t = tree("a*b+a*c+a*d+a*e")
    forms = evaluate_all(t, Config(), max_forms=10_000)[1]
    assert search(t, Config()).evaluated < forms


def test_nothing_to_improve():
    t = tree("a+b")
    rows, forms, _, result, best = solve(t, Config())
    assert best.tree.to_expr() == "(a + b)"
    assert result.best.tp == best.tp


def test_no_operations():
    rows, forms, _, result, best = solve(tree("a"), Config())
    assert best.tp == 0 and best.k_star is None and best.e_star is None


def test_swap_step():
    x = to_nary(tree("a/b*c"))
    assert {to_node(v).to_expr() for v in swap_step(x)} == {"((c / b) * a)", "((a * c) / b)"}


def test_patience_finds_two_step_improvement():
    t = tree("((((b/c)/(e-c))*((c*f)-(e+a)))-(a-(d*(c+d))))")
    assert search(t, Config(), patience=1).best.tp == 47
    assert search(t, Config()).best.tp == 46


def test_duplicates_merged():
    rows = evaluate_all(tree("a*b+a*c+a*d+a*e"), Config())[0]
    keys = [(canonical(r.tree), r.tp, r.words) for r in rows]
    assert len(keys) == len(set(keys))
    assert any(r.strategy == BOTH for r in rows)


def test_optimum_depends_on_architecture():
    t = tree("a*b+a*c+d*e+f*g")
    assert solve(t, Config(processors=2, t_mem=1))[-1].ops == 6
    assert solve(t, Config(processors=4, t_mem=0))[-1].ops == 7
