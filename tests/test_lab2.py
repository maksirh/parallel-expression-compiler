import math
import pytest

from parser.parser import analyze
from tree.builder import build_tree
from tree.balance import balance
from tree.evaluate import equivalent


def trees(expr):
    tokens, errors = analyze(expr)
    assert not errors, errors
    original = build_tree(tokens)
    return original, balance(original)


@pytest.mark.parametrize("expr, expected", [
    ("a+b*c",     "(a + (b * c))"),
    ("a-b-c",     "((a - b) - c)"),
    ("a/b/c",     "((a / b) / c)"),
    ("(a+b)*c",   "((a + b) * c)"),
    ("-a+b",      "((-a) + b)"),
    ("sin(x)*2",  "(sin(x) * 2)"),
])
def test_builder(expr, expected):
    original, _ = trees(expr)
    assert original.to_expr() == expected


@pytest.mark.parametrize("expr, n_operands", [
    ("a+b+c+d", 4),
    ("a+b+c+d+e+f+g+h", 8),
    ("a*b*c*d*e", 5),
    ("a-b-c-d-e-f", 6),
    ("a/b/c/d/e/f", 6),
])
def test_chain_height_is_log2(expr, n_operands):
    _, parallel = trees(expr)
    assert parallel.height == math.ceil(math.log2(n_operands))


def test_light_terms_combine_first():
    _, parallel = trees("a+b+c*d*e*f")
    assert parallel.height == 3


def test_all_negative_terms():
    _, parallel = trees("-a-b-c")
    assert parallel.height == 2


def test_height_never_grows():
    for expr in ["a+b", "a*(b+c)", "sin(a+b+c+d)*x", "(a+b)+c/d+g+(k/l+m+n)"]:
        original, parallel = trees(expr)
        assert parallel.height <= original.height


@pytest.mark.parametrize("expr", [
    "a-b-c-d+e*f*g*h",
    "(a+b)+c/d+g+(k/l+m+n)",
    "a/b/c/d/e/f",
    "-a-b-c",
    "a-(b-c)-(d-e)",
    "a/(b/c)/(d*e)",
    "-a*b/c",
    "sin(a+b+c+d)*x*y",
    "2*a-3*b+4/c",
])
def test_equivalent(expr):
    original, parallel = trees(expr)
    assert equivalent(original, parallel)

@pytest.mark.parametrize("expr, expected", [
    ("log(a,b)+c", "(log(a, b) + c)"),
    ("round(a/b, 2)", "round(a / b, 2)"),
])
def test_builder_two_arg_functions(expr, expected):
    original, _ = trees(expr)
    assert original.to_expr() == expected


@pytest.mark.parametrize("expr", ["log(a+b+c+d, 2)*x*y", "round(a/b/c, 2)+d"])
def test_two_arg_functions_equivalent(expr):
    original, parallel = trees(expr)
    assert equivalent(original, parallel)
    assert parallel.height <= original.height


@pytest.mark.parametrize("expr", ["sin(a,b)", "log(a,b,c)"])
def test_too_many_function_arguments(expr):
    tokens, errors = analyze(expr)
    assert any("аргумент" in msg for _, msg in errors)
    with pytest.raises(ValueError, match="аргумент"):
        build_tree(tokens)


@pytest.mark.parametrize("argv, expected", [
    (["-(a+b)"], ["--", "-(a+b)"]),
    (["--until", "1", "-a+b"], ["--until", "1", "--", "-a+b"]),
    (["-a", "+", "b", "--until", "1"], ["--until", "1", "--", "-a", "+", "b"]),
    (["--until=1", "-a"], ["--until=1", "--", "-a"]),
    (["--demo"], ["--demo", "--"]),
    (["--", "-a"], ["--", "-a"]),
    (["a+b"], ["--", "a+b"]),
    ([], ["--"]),
])
def test_cli_expression_starting_with_minus(argv, expected):
    from main import split_argv
    assert split_argv(argv) == expected
