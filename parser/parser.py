from lexer.lexer import Lexer, VARIABLE, NUMBER, OPERATOR, LPAREN, RPAREN, FUNCTION, COMMA, TWO_ARG_FUNCTIONS


S_START    = 'START'
S_OPERAND  = 'OPERAND'
S_OPERATOR = 'OPERATOR'
S_OPEN     = 'OPEN'
S_FUNC     = 'FUNC'


def kind(tok):
    if tok.type in (VARIABLE, NUMBER):
        return 'operand'
    if tok.type == OPERATOR:
        return 'addsub' if tok.value in '+-' else 'muldiv'
    if tok.type == LPAREN:
        return 'lparen'
    if tok.type == RPAREN:
        return 'rparen'
    if tok.type == FUNCTION:
        return 'func'
    if tok.type == COMMA:
        return 'comma'


TRANSITIONS = {
    (S_START, 'operand'): S_OPERAND,
    (S_START, 'addsub'):  S_OPERATOR,
    (S_START, 'lparen'):  S_OPEN,
    (S_START, 'func'):    S_FUNC,

    (S_OPERAND, 'addsub'): S_OPERATOR,
    (S_OPERAND, 'muldiv'): S_OPERATOR,
    (S_OPERAND, 'rparen'): S_OPERAND,
    (S_OPERAND, 'comma'):  S_OPEN,

    (S_OPERATOR, 'operand'): S_OPERAND,
    (S_OPERATOR, 'lparen'):  S_OPEN,
    (S_OPERATOR, 'func'):    S_FUNC,

    (S_OPEN, 'operand'): S_OPERAND,
    (S_OPEN, 'addsub'):  S_OPERATOR,
    (S_OPEN, 'lparen'):  S_OPEN,
    (S_OPEN, 'func'):    S_FUNC,

    (S_FUNC, 'lparen'): S_OPEN,
}


RECOVER = {
    'operand': S_OPERAND,
    'addsub':  S_OPERATOR,
    'muldiv':  S_OPERATOR,
    'lparen':  S_OPEN,
    'rparen':  None,
    'func':    S_FUNC,
    'comma':   S_OPEN,
}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.state = S_START
        self.prev = None
        self.open_stack = []
        self.errors = []

    def parse(self):
        for tok in self.tokens:
            k = kind(tok)
            new_state = TRANSITIONS.get((self.state, k))
            had_error = new_state is None
            if had_error:
                self.errors.append((tok.pos, self.error_message(k, tok)))
                new_state = RECOVER[k]
                if k == 'rparen':
                    new_state = S_OPERAND if self.open_stack else self.state
            self.check_paren(tok, had_error)
            self.state = new_state
            self.prev = tok

        self.check_end()
        return self.errors

    def check_paren(self, tok, had_error):
        if tok.type == LPAREN:
            is_func = self.prev is not None and self.prev.type == FUNCTION
            self.open_stack.append({'pos': tok.pos,
                                    'func': self.prev.value if is_func else None,
                                    'args': 1})
        elif tok.type == RPAREN:
            if self.open_stack:
                p = self.open_stack.pop()
                limit = 2 if p['func'] in TWO_ARG_FUNCTIONS else 1
                if p['func'] and p['args'] > limit:
                    self.errors.append((p['pos'], f"Функція '{p['func']}' приймає не більше "
                                                  f"{limit} аргумент(ів), передано {p['args']}"))
            elif not had_error:
                self.errors.append((tok.pos, "Зайва ')': немає відповідної '('"))
        elif tok.type == COMMA and not had_error:
            if not self.open_stack or self.open_stack[-1]['func'] is None:
                self.errors.append((tok.pos, "Кома дозволена лише між аргументами функції"))
            else:
                self.open_stack[-1]['args'] += 1

    def error_message(self, k, tok):
        s, v = self.state, tok.value
        if s == S_START:
            return f"Вираз не може починатися з '{v}'"
        if s == S_OPERAND:
            return f"Пропущена операція між '{self.prev.value}' і '{v}'"
        if s == S_OPERATOR:
            if k in ('addsub', 'muldiv'):
                return f"Дві операції поспіль: '{self.prev.value}{v}'"
            return f"Після операції '{self.prev.value}' не може йти '{v}'"
        if s == S_OPEN:
            if self.prev.type == COMMA:
                return f"Після ',' не може йти '{v}'"
            if k == 'rparen':
                return "Порожні дужки '()'"
            return f"Після '(' не може йти '{v}'"
        if s == S_FUNC:
            return f"Після функції '{self.prev.value}' має йти '('"
        return f"Неочікувана лексема '{v}'"

    def check_end(self):
        if self.prev is None:
            self.errors.append((0, "Порожній вираз"))
            return

        end = self.prev.pos + len(self.prev.value)
        if self.state == S_OPERATOR:
            self.errors.append((end, f"Вираз не може закінчуватися операцією '{self.prev.value}'"))
        elif self.state == S_OPEN:
            self.errors.append((end, f"Вираз не може закінчуватися '{self.prev.value}'"))
        elif self.state == S_FUNC:
            self.errors.append((end, f"Після функції '{self.prev.value}' немає аргументу"))

        for p in self.open_stack:
            self.errors.append((p['pos'], "Незакрита дужка '('"))


def analyze(expr):
    tokens, lex_errors = Lexer(expr).tokenize()
    syn_errors = Parser(tokens).parse()
    return tokens, sorted(lex_errors + syn_errors, key=lambda e: e[0])


if __name__ == "__main__":
    tests = [
        "a+b", "-a*(b+1)", "((a+b)*c)", "sin(x)*2.5",
        "*a+b", "a++b", "a+", "a b", "sin x", "a*()",
        "(a+b", "a+b)", ")a+b(", "((a)", "a)(b", "",
    ]
    for expr in tests:
        _, errors = analyze(expr)
        print(f"{expr!r:14} ->", "OK" if not errors else "")
        for pos, msg in errors:
            print(f"    [поз. {pos}] {msg}")