from itertools import combinations, islice, permutations, product

from tree.node import Node
from tree.nary import Sum, Prod, Func, to_nary, to_node, key


def variants(x, limit):
    if isinstance(x, Node):
        yield x
    elif isinstance(x, Func):
        for args in product(*[list(islice(variants(a, limit), limit)) for a in x.args]):
            yield Func(x.name, list(args))
    else:
        inner = [[(flag, v) for v in islice(variants(t, limit), limit)] for flag, t in x.items]
        for items in product(*inner):
            for order in permutations(range(len(items))):
                if isinstance(x, Prod) and not items[order[0]][0]:
                    continue
                yield type(x)([items[i] for i in order])


def forms(tree, max_forms=50):
    seen, result = set(), []
    for v in variants(to_nary(tree), max_forms):
        k = key(v)
        if k not in seen:
            seen.add(k)
            result.append(to_node(v))
            if len(result) >= max_forms:
                break
    return result


def swap_step(x):
    if isinstance(x, (Sum, Prod)):
        for i, j in combinations(range(len(x.items)), 2):
            items = list(x.items)
            items[i], items[j] = items[j], items[i]
            if isinstance(x, Prod) and not items[0][0]:
                continue
            yield type(x)(items)
