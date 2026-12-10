from itertools import islice, permutations, product

from tree.node import Node
from tree.nary import Sum, Prod, Func, to_nary, to_node, key


def variants(x):
    if isinstance(x, Node):
        yield x
    elif isinstance(x, Func):
        for args in product(*[list(variants(a)) for a in x.args]):
            yield Func(x.name, list(args))
    else:
        inner = [[(flag, v) for v in variants(t)] for flag, t in x.items]
        for order in permutations(range(len(inner))):
            if isinstance(x, Prod) and not x.items[order[0]][0]:
                continue
            for items in product(*[inner[i] for i in order]):
                yield type(x)(list(items))


def forms(tree, max_forms=50):
    seen, result = set(), []
    for v in variants(to_nary(tree)):
        k = key(v)
        if k not in seen:
            seen.add(k)
            result.append(to_node(v))
            if len(result) >= max_forms:
                break
    return result
