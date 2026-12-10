from dataclasses import dataclass

from tree.node import Node, OP, NEG, FUNC, op, neg, func, num


@dataclass
class Sum:
    items: list


@dataclass
class Prod:
    items: list


@dataclass
class Func:
    name: str
    args: list


def is_additive(node):
    return node.kind == NEG or (node.kind == OP and node.value in '+-')


def is_multiplicative(node):
    return node.kind == OP and node.value in '*/'


def collect_terms(node, positive, out):
    if node.kind == OP and node.value == '+':
        collect_terms(node.left, positive, out)
        collect_terms(node.right, positive, out)
    elif node.kind == OP and node.value == '-':
        collect_terms(node.left, positive, out)
        collect_terms(node.right, not positive, out)
    elif node.kind == NEG:
        collect_terms(node.left, not positive, out)
    else:
        out.append((positive, to_nary(node)))


def collect_factors(node, multiply, out):
    if node.kind == OP and node.value == '*':
        collect_factors(node.left, multiply, out)
        collect_factors(node.right, multiply, out)
    elif node.kind == OP and node.value == '/':
        collect_factors(node.left, multiply, out)
        collect_factors(node.right, not multiply, out)
    else:
        out.append((multiply, to_nary(node)))


def to_nary(node):
    if node.is_leaf:
        return node
    if node.kind == FUNC:
        return Func(node.value, [to_nary(c) for c in (node.left, node.right) if c])
    items = []
    if is_additive(node):
        collect_terms(node, True, items)
        return Sum(items)
    if is_multiplicative(node):
        collect_factors(node, True, items)
        return Prod(items)
    raise ValueError(f"Невідомий вузол {node}")


def to_node(x):
    if isinstance(x, Node):
        return x
    if isinstance(x, Func):
        return func(x.name, *[to_node(a) for a in x.args])
    if isinstance(x, Sum):
        positive, first = x.items[0]
        node = to_node(first) if positive else neg(to_node(first))
        for positive, t in x.items[1:]:
            node = op('+' if positive else '-', node, to_node(t))
        return node
    if isinstance(x, Prod):
        multiply, first = x.items[0]
        node = to_node(first) if multiply else op('/', num('1'), to_node(first))
        for multiply, f in x.items[1:]:
            node = op('*' if multiply else '/', node, to_node(f))
        return node
    raise ValueError(f"Невідомий елемент {x}")


def key(x):
    return to_node(x).to_expr()


def normalize(node):
    return to_node(to_nary(node))


def everywhere(x, local):
    yield from local(x)
    if isinstance(x, Func):
        for k, a in enumerate(x.args):
            for new in everywhere(a, local):
                args = list(x.args)
                args[k] = new
                yield Func(x.name, args)
    elif isinstance(x, (Sum, Prod)):
        for k, (flag, t) in enumerate(x.items):
            for new in everywhere(t, local):
                items = list(x.items)
                items[k] = (flag, new)
                yield type(x)(items)
