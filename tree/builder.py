from lexer.lexer import VARIABLE, NUMBER, OPERATOR, LPAREN, RPAREN, FUNCTION, COMMA, TWO_ARG_FUNCTIONS
from tree.node import var, num, op, neg, func


class Builder:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def advance(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, tok_type):
        tok = self.advance()
        if tok is None or tok.type != tok_type:
            raise ValueError(f"Очікувалось {tok_type}, отримано {tok}")
        return tok

    def is_op(self, chars):
        tok = self.peek()
        return tok is not None and tok.type == OPERATOR and tok.value in chars

    def build(self):
        node = self.parse_expr()
        if self.peek() is not None:
            raise ValueError(f"Зайва лексема {self.peek()}")
        return node

    def parse_expr(self):
        node = self.parse_term()
        while self.is_op('+-'):
            o = self.advance().value
            node = op(o, node, self.parse_term())
        return node

    def parse_term(self):
        node = self.parse_factor()
        while self.is_op('*/'):
            o = self.advance().value
            node = op(o, node, self.parse_factor())
        return node

    def parse_factor(self):
        tok = self.advance()
        if tok is None:
            raise ValueError("Несподіваний кінець виразу")

        if tok.type == OPERATOR and tok.value == '-':
            return neg(self.parse_factor())
        if tok.type == OPERATOR and tok.value == '+':
            return self.parse_factor()
        if tok.type == NUMBER:
            return num(tok.value)
        if tok.type == VARIABLE:
            return var(tok.value)
        if tok.type == FUNCTION:
            self.expect(LPAREN)
            args = [self.parse_expr()]
            while self.peek() is not None and self.peek().type == COMMA:
                self.advance()
                args.append(self.parse_expr())
            self.expect(RPAREN)
            max_args = 2 if tok.value in TWO_ARG_FUNCTIONS else 1
            if len(args) > max_args:
                raise ValueError(
                    f"Функція '{tok.value}' приймає не більше {max_args} аргумент(ів), передано {len(args)}")
            return func(tok.value, *args)
        if tok.type == LPAREN:
            node = self.parse_expr()
            self.expect(RPAREN)
            return node

        raise ValueError(f"Неочікувана лексема {tok}")


def build_tree(tokens):
    return Builder(tokens).build()