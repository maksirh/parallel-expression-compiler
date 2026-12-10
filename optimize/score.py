from dataclasses import dataclass

from tree.node import Node
from tree.nary import normalize
from tree.balance import balance
from sim.tasks import build_tasks
from sim.vliw import simulate, DURATION, PRIORITY
from sim.metrics import metrics, sequential_time

AS_IS, BALANCED = 'як є', 'ЛР2'
TREE_KINDS = (AS_IS, BALANCED)
STRATEGIES = (DURATION, PRIORITY)


@dataclass
class Row:
    source: str
    form: Node
    tree_kind: str
    strategy: str
    tree: Node
    height: int
    width: int
    ops: int
    words: int
    t1: int
    tp: int
    k: float
    e: float
    k_star: float
    e_star: float


def original_t1(original, config):
    return sequential_time(build_tasks(original, config), config)


def make_tree(form, tree_kind):
    return normalize(form) if tree_kind == AS_IS else balance(form)


def evaluate(form, source, tree_kind, strategy, config, t1_original):
    tree = make_tree(form, tree_kind)
    schedule = simulate(tree, config, strategy)
    m = metrics(schedule)
    k_star = t1_original / m.tp if m.tp else None
    return Row(
        source=source, form=form, tree_kind=tree_kind, strategy=strategy, tree=tree,
        height=tree.height, width=tree.width, ops=len(schedule.tasks), words=m.words,
        t1=m.t1, tp=m.tp, k=m.speedup, e=m.efficiency,
        k_star=k_star, e_star=k_star / config.processors if k_star is not None else None,
    )


def sort_key(row):
    return (row.tp, row.ops, row.words, row.height)


def best_row(form, source, config, t1_original):
    rows = [evaluate(form, source, kind, strategy, config, t1_original)
            for kind in TREE_KINDS for strategy in STRATEGIES]
    return min(rows, key=sort_key)
