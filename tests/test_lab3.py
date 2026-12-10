import pytest

from parser.parser import analyze
from tree.builder import build_tree
from tree.evaluate import equivalent
from tree.node import strip_parens
from transforms.commutative import forms


def tree(expr):
    tokens, errors = analyze(expr)
    assert not errors, errors
    return build_tree(tokens)


def exprs(expr, max_forms=50):
    return [strip_parens(f.to_expr()) for f in forms(tree(expr), max_forms)]


@pytest.mark.parametrize("expr, count", [
    ("a+b+c", 6),
    ("a*b+c", 4),
    ("a/b*c", 4),
    ("a-b", 2),
    ("log(a, b+c)", 2),
    ("a+a", 1),
    ("(a+b)*(c+d)", 8),
])
def test_number_of_forms(expr, count):
    assert len(exprs(expr)) == count


def test_original_form_first():
    assert exprs("c-b+a")[0] == "(c - b) + a"


def test_no_duplicates():
    result = exprs("a+b+c+d")
    assert len(result) == len(set(result)) == 24


def test_sign_moves_with_term():
    assert set(exprs("a-b")) == {"a - b", "(-b) + a"}


def test_divisor_never_first():
    assert all(not f.startswith("(1 /") for f in exprs("a/b/c*d"))


def test_function_arguments_not_swapped():
    assert all(f.startswith("log(a,") for f in exprs("log(a, b+c)"))


def test_outer_group_permuted_first():
    heights = {f.height for f in forms(tree("a+b+c+d+e+f*g*h*i"), max_forms=8)}
    assert len(heights) > 1


def test_large_expression_is_fast():
    t = tree("(a+b+c+d+e+f+g+h+q+r)*(i+j+k+l+m+n+o+p+w+z)")
    assert len(forms(t, max_forms=50)) == 50


def test_limit():
    assert len(exprs("a+b+c+d+e+f+g+h", max_forms=30)) == 30


@pytest.mark.parametrize("expr", ["a-b*c+d/e", "a/b*c-d", "sin(a+b)*c-d", "-a-b*c"])
def test_all_forms_equivalent(expr):
    t = tree(expr)
    assert all(equivalent(t, f) for f in forms(t))
