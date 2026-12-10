import pytest

from parser.parser import analyze
from tree.builder import build_tree
from tree.evaluate import equivalent
from tree.node import strip_parens
from transforms.distributive import forms


def tree(expr):
    tokens, errors = analyze(expr)
    assert not errors, errors
    return build_tree(tokens)


def exprs(expr):
    return [strip_parens(f.to_expr()) for f in forms(tree(expr))]


def op_count(t):
    return sum(len(level) for level in t.get_levels())


@pytest.mark.parametrize("expr, expected", [
    ("a*b+a*c", "a * (b + c)"),
    ("a*b-a*c", "a * (b - c)"),
    ("a/c+b/c", "(a + b) / c"),
    ("x*(a+b)+y*(a+b)", "(a + b) * (x + y)"),
    ("sin(a*b+a*c)", "sin(a * (b + c))"),
    ("-a*b+a*c", "a * ((-b) + c)"),
    ("a*a*b+a*c", "a * ((a * b) + c)"),
    ("a*b*c+a*b*d", "a * ((b * c) + (b * d))"),
    ("a*b*c+a*b*d", "(a * b) * (c + d)"),
    ("a*b*c+a*b*d+a*e", "a * ((b * (c + d)) + e)"),
    ("a*b+a*c-d", "(a * (b + c)) - d"),
])
def test_factor_is_extracted(expr, expected):
    assert expected in exprs(expr)


@pytest.mark.parametrize("expr", ["a*c+b/c", "a+b", "a*b+a", "2*a+4*b", "a*b"])
def test_nothing_to_extract(expr):
    assert len(exprs(expr)) == 1


def test_original_form_first():
    assert exprs("a*b+a*c")[0] == "(a * b) + (a * c)"


def test_fewer_operations():
    result = forms(tree("a*b+a*c+a*d"))
    assert [op_count(f) for f in result] == [5, 3]


@pytest.mark.parametrize("expr", [
    "a*b+a*c+a*d", "x*(a+b)+y*(a+b)", "a/c-b/c+d", "-a*b-a*c", "a*b*c+a*b*d+e*a", "sin(a*b+a*c)*d",
])
def test_all_forms_equivalent(expr):
    t = tree(expr)
    assert all(equivalent(t, f) for f in forms(t))
