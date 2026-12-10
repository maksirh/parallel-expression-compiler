from dataclasses import dataclass


VARIABLE = 'VARIABLE'
NUMBER   = 'NUMBER'
OPERATOR = 'OPERATOR'
LPAREN   = 'LPAREN'
RPAREN   = 'RPAREN'
FUNCTION = 'FUNCTION'
COMMA = 'COMMA'


FUNCTIONS = {
    'sin', 'cos', 'tan', 'cot',
    'asin', 'acos', 'atan', 'acot',
    'sinh', 'cosh', 'tanh',
    'sqrt', 'exp', 'ln', 'log', 'log10', 'log2',
    'abs', 'sign', 'floor', 'ceil', 'round',
}

TWO_ARG_FUNCTIONS = {'log', 'round'}

@dataclass
class Token:
    type: str
    value: str
    pos: int


class Lexer:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.tokens = []
        self.errors = []

    def tokenize(self):
        while self.pos < len(self.text):
            ch = self.text[self.pos]
            if ch.isspace():
                self.pos += 1
            elif ch.isdigit() or ch == '.':
                self.read_number()
            elif ch.isalpha() or ch == '_':
                self.read_name()
            elif ch in '+-*/':
                self.tokens.append(Token(OPERATOR, ch, self.pos))
                self.pos += 1
            elif ch == '(':
                self.tokens.append(Token(LPAREN, ch, self.pos))
                self.pos += 1
            elif ch == ')':
                self.tokens.append(Token(RPAREN, ch, self.pos))
                self.pos += 1
            elif ch == ',':
                self.tokens.append(Token(COMMA, ch, self.pos))
                self.pos += 1
            else:
                self.errors.append((self.pos, f"Недопустимий символ '{ch}'"))
                self.pos += 1
        return self.tokens, self.errors


    def read_number(self):
        start = self.pos
        dots = 0
        while self.pos < len(self.text) and (self.text[self.pos].isdigit() or self.text[self.pos] == '.'):
            if self.text[self.pos] == '.':
                dots += 1
            self.pos += 1

        if self.pos < len(self.text) and (self.text[self.pos].isalpha() or self.text[self.pos] == '_'):
            while self.pos < len(self.text) and (self.text[self.pos].isalnum() or self.text[self.pos] == '_'):
                self.pos += 1
            bad = self.text[start:self.pos]
            self.errors.append((start, f"Неправильне ім'я '{bad}': не може починатися з цифри"))
            self.tokens.append(Token(VARIABLE, bad, start))
            return

        num = self.text[start:self.pos]
        if dots > 1:
            self.errors.append((start, f"Неправильна константа '{num}': кілька крапок"))
        elif num.startswith('.'):
            self.errors.append((start, f"Неправильна константа '{num}': немає цифр перед крапкою"))
        elif num.endswith('.'):
            self.errors.append((start, f"Неправильна константа '{num}': немає цифр після крапки"))
        self.tokens.append(Token(NUMBER, num, start))


    def read_name(self):
        start = self.pos
        while self.pos < len(self.text) and (self.text[self.pos].isalnum() or self.text[self.pos] == '_'):
            self.pos += 1
        name = self.text[start:self.pos]

        if name in FUNCTIONS:
            self.tokens.append(Token(FUNCTION, name, start))
        else:
            self.tokens.append(Token(VARIABLE, name, start))




if __name__ == "__main__":
    tokens, errors = Lexer("a+b*(c-1.5)").tokenize()
    for t in tokens:
        print(t)


