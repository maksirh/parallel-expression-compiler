import heapq
import itertools

from tree.node import Node, OP, NEG, FUNC, op, neg, func, num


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
        out.append((positive, balance(node)))


def collect_factors(node, multiply, out):
    if node.kind == OP and node.value == '*':
        collect_factors(node.left, multiply, out)
        collect_factors(node.right, multiply, out)
    elif node.kind == OP and node.value == '/':
        collect_factors(node.left, multiply, out)
        collect_factors(node.right, not multiply, out)
    else:
        out.append((multiply, balance(node)))


def combine(items, same_op, inverse_op):
    # щоразу з'єднуємо два найнижчі піддерева
    order = itertools.count()
    heap = [(node.height, next(order), positive, node) for positive, node in items]
    heapq.heapify(heap)

    while len(heap) > 1:
        _, _, p1, a = heapq.heappop(heap)
        _, _, p2, b = heapq.heappop(heap)

        if p1 and p2:
            positive, node = True, op(same_op, a, b)
        elif p1:
            positive, node = True, op(inverse_op, a, b)
        elif p2:
            positive, node = True, op(inverse_op, b, a)
        else:
            positive, node = False, op(same_op, a, b)

        heapq.heappush(heap, (node.height, next(order), positive, node))

    _, _, positive, node = heap[0]
    return positive, node


def balance(node: Node) -> Node:
    if node.is_leaf:
        return node

    if node.kind == FUNC:
        return func(node.value, balance(node.left), balance(node.right) if node.right else None)

    if node.kind == NEG or node.value in '+-':
        terms = []
        collect_terms(node, True, terms)
        if not any(positive for positive, _ in terms):
            # -a-b-c → (-a)-(b+c)
            i = min(range(len(terms)), key=lambda j: terms[j][1].height)
            terms[i] = (True, neg(terms[i][1]))
        positive, root = combine(terms, '+', '-')
        return root if positive else neg(root)

    if node.value in '*/':
        factors = []
        collect_factors(node, True, factors)
        positive, root = combine(factors, '*', '/')
        return root if positive else op('/', num('1'), root)

    raise ValueError(f"Невідомий вузол {node}")