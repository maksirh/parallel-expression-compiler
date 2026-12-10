import pytest

from parser.parser import analyze
from tree.builder import build_tree
from tree.evaluate import equivalent
from tree.nary import Sum, Prod, Func, to_nary, to_node, key


def tree(expr):
    tokens, errors = analyze(expr)
    assert not errors, errors
    return build_tree(tokens)


def flat(x):
    if isinstance(x, (Sum, Prod)):
        return [(flag, flat(t)) for flag, t in x.items]
    return key(x)


@pytest.mark.parametrize("expr", [
    "a+b", "a-b-c", "a-(b-c)", "-a-b", "-(a+b)", "a*b*c", "a/b/c", "a/(b/c)",
    "a*(b+c)", "(a+b)*(c-d)", "a-b*c+(d+e)", "a/b*(c+d)", "-a*b", "a*(-b)",
    "sin(a+b)*c", "log(a*b, c+d)", "round(a/b, 2)-c", "2*a+4/b", "a", "-a",
])
def test_round_trip_is_equivalent(expr):
    t = tree(expr)
    assert equivalent(t, to_node(to_nary(t)))


def test_sum_flattens_nested_minus():
    assert flat(to_nary(tree("a-(b-c)"))) == [(True, "a"), (False, "b"), (True, "c")]


def test_prod_flattens_nested_division():
    assert flat(to_nary(tree("a/(b/c)"))) == [(True, "a"), (False, "b"), (True, "c")]


def test_mixed_levels():
    assert flat(to_nary(tree("a-b*c+(d+e)"))) == [
        (True, "a"), (False, [(True, "b"), (True, "c")]), (True, "d"), (True, "e"),
    ]


def test_function_keeps_arguments():
    x = to_nary(tree("log(a+b, c)"))
    assert isinstance(x, Func) and x.name == "log"
    assert flat(x.args[0]) == [(True, "a"), (True, "b")]


@pytest.mark.parametrize("expr, expected", [
    ("a-b+c", "((a - b) + c)"),
    ("-a+b", "((-a) + b)"),
    ("a/b", "(a / b)"),
])
def test_to_node_left_associative(expr, expected):
    assert to_node(to_nary(tree(expr))).to_expr() == expected


def test_to_node_leading_divisor():
    assert to_node(Prod([(False, tree("b")), (True, tree("a"))])).to_expr() == "((1 / b) * a)"
