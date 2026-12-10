import math
import random

from tree.node import NEG, FUNC, VAR, NUM

FUNCS = {
    'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'cot': lambda x: 1 / math.tan(x),
    'asin': math.asin, 'acos': math.acos, 'atan': math.atan, 'acot': lambda x: math.atan(1 / x),
    'sinh': math.sinh, 'cosh': math.cosh, 'tanh': math.tanh,
    'sqrt': math.sqrt, 'exp': math.exp, 'ln': math.log, 'log': math.log,
    'log10': math.log10, 'log2': math.log2,
    'abs': abs, 'sign': lambda x: (x > 0) - (x < 0),
    'floor': math.floor, 'ceil': math.ceil, 'round': lambda x, n=0: round(x, int(n)),
}


def evaluate(node, env):
    if node.kind == NUM:
        return float(node.value)
    if node.kind == VAR:
        return env[node.value]
    if node.kind == NEG:
        return -evaluate(node.left, env)
    if node.kind == FUNC:
        args = [evaluate(c, env) for c in (node.left, node.right) if c]
        return FUNCS[node.value](*args)

    a, b = evaluate(node.left, env), evaluate(node.right, env)
    if node.value == '+': return a + b
    if node.value == '-': return a - b
    if node.value == '*': return a * b
    if node.value == '/': return a / b
    raise ValueError(f"Невідома операція {node.value}")


def variables(node, out=None):
    out = set() if out is None else out
    if node.kind == VAR:
        out.add(node.value)
    for child in (node.left, node.right):
        if child:
            variables(child, out)
    return out


def equivalent(t1, t2, trials=20):
    names = variables(t1) | variables(t2)
    checked = 0
    for _ in range(trials * 5):
        env = {n: random.uniform(0.5, 2.0) for n in names}
        try:
            v1, v2 = evaluate(t1, env), evaluate(t2, env)
        except (ZeroDivisionError, ValueError, OverflowError):
            continue
        if not math.isclose(v1, v2, rel_tol=1e-9, abs_tol=1e-9):
            return False
        checked += 1
        if checked >= trials:
            break
    return True