import pytest

from lexer.lexer import Lexer, VARIABLE, NUMBER, OPERATOR, LPAREN, RPAREN, FUNCTION
from parser.parser import analyze


def errors_of(expr):
    return [msg for _, msg in analyze(expr)[1]]



def test_lexer_token_types():
    tokens, errors = Lexer("sin(x)+2.5*y").tokenize()
    assert errors == []
    assert [t.type for t in tokens] == [
        FUNCTION, LPAREN, VARIABLE, RPAREN, OPERATOR, NUMBER, OPERATOR, VARIABLE,
    ]


def test_lexer_token_positions_skip_spaces():
    tokens, _ = Lexer("a  +  b").tokenize()
    assert [(t.value, t.pos) for t in tokens] == [("a", 0), ("+", 3), ("b", 6)]


def test_lexer_invalid_character():
    _, errors = Lexer("a+b$").tokenize()
    assert errors == [(3, "Недопустимий символ '$'")]


@pytest.mark.parametrize("expr, fragment", [
    ("1..2", "кілька крапок"),
    (".5", "немає цифр перед крапкою"),
    ("5.", "немає цифр після крапки"),
])
def test_lexer_bad_constants(expr, fragment):
    _, errors = Lexer(expr).tokenize()
    assert len(errors) == 1
    assert fragment in errors[0][1]


def test_lexer_name_starting_with_digit():
    tokens, errors = Lexer("2abc").tokenize()
    assert tokens[0].value == "2abc"
    assert "не може починатися з цифри" in errors[0][1]



@pytest.mark.parametrize("expr", [
    "a+b",
    "-a*(b+1)",
    "((a+b)*c)",
    "sin(x)*2.5",
    "a/(b+c)/d",
    "(+a)",
    "-(-a)",
])
def test_valid_expressions(expr):
    assert errors_of(expr) == []

@pytest.mark.parametrize("expr, op", [("*a+b", "*"), ("/a", "/"), (")a", ")")])
def test_error_at_start(expr, op):
    assert f"Вираз не може починатися з '{op}'" in errors_of(expr)



def test_error_ends_with_operator():
    assert errors_of("a+") == ["Вираз не може закінчуватися операцією '+'"]


def test_error_function_without_argument_at_end():
    assert errors_of("a+sin") == ["Після функції 'sin' немає аргументу"]


def test_error_double_operator():
    assert errors_of("a++b") == ["Дві операції поспіль: '++'"]


@pytest.mark.parametrize("expr", ["a b", "a(b)", "(a)(b)", "(a)b", "2(a)"])
def test_error_missing_operator(expr):
    errs = errors_of(expr)
    assert len(errs) == 1
    assert errs[0].startswith("Пропущена операція")


def test_error_muldiv_after_open_paren():
    assert errors_of("(*a)") == ["Після '(' не може йти '*'"]


def test_error_function_without_paren():
    assert errors_of("sin x") == ["Після функції 'sin' має йти '('"]



@pytest.mark.parametrize("expr, expected", [
    ("(a+b", "Незакрита дужка '('"),
    ("a+b)", "Зайва ')': немає відповідної '('"),
    ("a*()", "Порожні дужки '()'"),
])
def test_paren_errors(expr, expected):
    assert expected in errors_of(expr)


def test_empty_expression_and_errors_sorted_by_position():
    assert errors_of("") == ["Порожній вираз"]
    positions = [pos for pos, _ in analyze(")a+b(")[1]]
    assert positions == sorted(positions)


@pytest.mark.parametrize("expr", ["a*()", "sin()"])
def test_empty_parens_single_error(expr):
    assert errors_of(expr) == ["Порожні дужки '()'"]


@pytest.mark.parametrize("expr", ["log(a,b)", "log(a, b+1)*2"])
def test_function_with_several_arguments(expr):
    assert errors_of(expr) == []


@pytest.mark.parametrize("expr", ["a,b", "(a,b)"])
def test_comma_outside_function(expr):
    assert errors_of(expr) == ["Кома дозволена лише між аргументами функції"]


@pytest.mark.parametrize("expr, expected", [
    ("sin(a,b)", "Функція 'sin' приймає не більше 1 аргумент(ів), передано 2"),
    ("log(a,b,c)", "Функція 'log' приймає не більше 2 аргумент(ів), передано 3"),
    ("round(a,b,c)+sin(x)", "Функція 'round' приймає не більше 2 аргумент(ів), передано 3"),
])
def test_too_many_function_arguments(expr, expected):
    assert errors_of(expr) == [expected]


@pytest.mark.parametrize("expr", ["log(a,b)", "round(a/b, 2)", "sin(log(a,b))", "log(sin(a), (b+c))"])
def test_allowed_function_arguments(expr):
    assert errors_of(expr) == []


def test_comma_in_nested_parens_inside_function():
    assert errors_of("log((a,b))") == ["Кома дозволена лише між аргументами функції"]
