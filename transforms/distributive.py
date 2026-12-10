from collections import deque

from tree.nary import Sum, Prod, to_nary, to_node, key, normalize, everywhere


def is_negation(x):
    return isinstance(x, Sum) and len(x.items) == 1 and not x.items[0][0]


def split_term(positive, term):
    factors = []
    for flag, f in (term.items if isinstance(term, Prod) else [(True, term)]):
        if is_negation(f):
            positive = not positive
            f = f.items[0][1]
        factors.append((flag, f))
    return positive, factors


def remove_factor(factors, fkey):
    for i, (flag, f) in enumerate(factors):
        if (flag, key(f)) == fkey:
            return factors[:i] + factors[i + 1:]
    return None


def as_term(factors):
    if len(factors) == 1 and factors[0][0]:
        return factors[0][1]
    return Prod(factors)


def factor_out(x):
    if not isinstance(x, Sum):
        return
    signs, terms = zip(*[split_term(positive, t) for positive, t in x.items])
    candidates = {}
    for factors in terms:
        for flag, f in factors:
            candidates.setdefault((flag, key(f)), (flag, f))

    for fkey, factor in candidates.items():
        group = []
        for i, factors in enumerate(terms):
            rest = remove_factor(factors, fkey)
            if rest:
                group.append((i, rest))
        if len(group) < 2:
            continue

        inner = Sum([(signs[i], as_term(rest)) for i, rest in group])
        new_term = Prod([factor, (True, inner)] if factor[0] else [(True, inner), factor])
        first = group[0][0]
        taken = {i for i, _ in group}
        items = []
        for i, item in enumerate(x.items):
            if i == first:
                items.append((True, new_term))
            elif i not in taken:
                items.append(item)
        yield Sum(items)


def forms(tree, max_forms=50):
    start = normalize(tree)
    seen, result = {start.to_expr()}, [start]
    queue = deque([start])
    while queue and len(result) < max_forms:
        cur = queue.popleft()
        for v in everywhere(to_nary(cur), factor_out):
            node = normalize(to_node(v))
            k = node.to_expr()
            if k not in seen:
                seen.add(k)
                result.append(node)
                queue.append(node)
                if len(result) >= max_forms:
                    break
    return result
