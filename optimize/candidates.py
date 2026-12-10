from tree.node import canonical
from tree.nary import normalize
from transforms import commutative, distributive
from optimize.score import evaluate, original_t1, sort_key, TREE_KINDS, STRATEGIES

ORIGINAL, LAB3, LAB4 = 'початковий', 'ЛР3', 'ЛР4'
BOTH = 'обидві'


def collect_forms(original, max_forms=50):
    forms = [(ORIGINAL, original)]
    forms += [(LAB3, f) for f in commutative.forms(original, max_forms)[1:]]
    forms += [(LAB4, f) for f in distributive.forms(original, max_forms)[1:]]
    return forms


def evaluate_all(original, config, max_forms=50):
    t1 = original_t1(original, config)
    forms = collect_forms(original, max_forms)
    rows, seen, evaluated = [], {}, 0
    for source, form in forms:
        for kind in TREE_KINDS:
            for strategy in STRATEGIES:
                row = evaluate(form, source, kind, strategy, config, t1)
                evaluated += 1
                k = (canonical(row.tree), row.tp, row.words)
                if k in seen:
                    first = seen[k]
                    if first.strategy != row.strategy:
                        first.strategy = BOTH
                    continue
                seen[k] = row
                rows.append(row)
    rows.sort(key=sort_key)
    return rows, len(forms), evaluated


def optimal(rows):
    best = sort_key(rows[0])[:1]
    return [r for r in rows if sort_key(r)[:1] == best]
