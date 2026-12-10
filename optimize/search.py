from dataclasses import dataclass, field

from tree.nary import to_nary, to_node, normalize, everywhere
from transforms.commutative import swap_step
from transforms.distributive import factor_out
from optimize.score import best_row, original_t1, sort_key

SEARCH = 'пошук'


@dataclass
class Step:
    number: int
    evaluated: int
    best: object
    improved: bool


@dataclass
class SearchResult:
    best: object
    steps: list = field(default_factory=list)
    evaluated: int = 0


def neighbors(form):
    nary = to_nary(form)
    for v in everywhere(nary, factor_out):
        yield normalize(to_node(v))
    for v in everywhere(nary, swap_step):
        yield to_node(v)


def search(original, config, beam=5, depth=8, patience=2):
    t1 = original_t1(original, config)
    start = normalize(original)
    seen = {start.to_expr()}
    best = best_row(start, SEARCH, config, t1)
    result = SearchResult(best, [Step(0, 1, best, True)], 1)
    frontier, stale = [start], 0

    for number in range(1, depth + 1):
        candidates = []
        for form in frontier:
            for n in neighbors(form):
                k = n.to_expr()
                if k not in seen:
                    seen.add(k)
                    candidates.append(best_row(n, SEARCH, config, t1))
        if not candidates:
            break
        candidates.sort(key=sort_key)
        result.evaluated += len(candidates)
        frontier = [r.form for r in candidates[:beam]]
        improved = sort_key(candidates[0]) < sort_key(best)
        if improved:
            best, stale = candidates[0], 0
        else:
            stale += 1
        result.steps.append(Step(number, len(candidates), candidates[0], improved))
        if stale >= patience:
            break

    result.best = best
    return result
