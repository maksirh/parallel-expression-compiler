import pytest

from parser.parser import analyze
from tree.builder import build_tree
from tree.balance import balance
from sim.config import Config, parse_times, DEFAULT_TIMES
from sim.tasks import build_tasks
from sim.vliw import simulate, DURATION, PRIORITY
from sim.metrics import metrics, sequential_time
from sim.gantt import timeline, tacts


def parallel(expr):
    tokens, errors = analyze(expr)
    assert not errors, errors
    return balance(build_tree(tokens))


EXPRS = [
    "a*b+c*d", "a-b-c-d", "a*b+c*d+e/f+g/h", "a+b+c+d+e+f+g+h", "a/b/c/d/e/f",
    "(a+b)+c/d+g+(k/l+m+n)", "sin(a+b+c+d)*x*y", "log(a*b, c+d)-e", "-a-b-c",
    "a*(b+c)-d/e", "a*b*c*d+e", "-(a*b)+c", "x*(a+b)+y*(a+b)", "a+b",
]


@pytest.mark.parametrize("expr, t1, tp, words", [
    ("a*b+c*d", 14, 12, 2),
    ("a-b-c-d", 12, 11, 2),
    ("a*b+c*d+e/f+g/h", 36, 29, 4),
])
def test_hand_examples(expr, t1, tp, words):
    m = metrics(simulate(parallel(expr)))
    assert (m.t1, m.tp, m.words) == (t1, tp, words)


def test_hand_example_1_details():
    m = metrics(simulate(parallel("a*b+c*d")))
    assert (m.memory_time, m.sequential_compute, m.compute_time) == (9, 5, 3)
    assert round(m.speedup, 2) == 1.17 and round(m.efficiency, 2) == 0.58


def test_good_packing_pairs_equal_durations():
    words = simulate(parallel("a*b+c*d+e/f+g/h")).words
    assert [sorted(t.op for t in w.tasks) for w in words] == [['/', '/'], ['*', '*'], ['+', '+'], ['+']]


def test_priority_strategy_not_better():
    tree = parallel("a*b+c*d+e/f+g/h")
    assert simulate(tree, strategy=PRIORITY).total_time >= simulate(tree, strategy=DURATION).total_time


@pytest.mark.parametrize("expr", EXPRS)
@pytest.mark.parametrize("strategy", [DURATION, PRIORITY])
def test_invariants(expr, strategy):
    config = Config()
    tree = parallel(expr)
    s = simulate(tree, config, strategy)
    m = metrics(s)
    word_of = {t.id: n for n, w in enumerate(s.words) for t in w.tasks}

    assert all(1 <= len(w.tasks) <= config.processors for w in s.words)
    assert sorted(word_of) == sorted(t.id for t in s.tasks)
    assert sum(len(w.tasks) for w in s.words) == len(s.tasks)
    for t in s.tasks:
        assert all(word_of[d] < word_of[t.id] for d in t.deps)
    for w in s.words:
        ids = {t.id for t in w.tasks}
        assert all(not (set(t.deps) & ids) for t in w.tasks)
    assert 1 <= m.speedup <= config.processors
    assert 0 < m.efficiency <= 1
    assert m.tp == m.memory_time + m.compute_time
    assert m.t1 == m.memory_time + m.sequential_compute
    assert len(s.words) >= tree.height


@pytest.mark.parametrize("expr", EXPRS)
def test_single_processor(expr):
    tree = parallel(expr)
    one = simulate(tree, Config(processors=1))
    m = metrics(one)
    assert m.tp == m.t1 and m.speedup == 1
    assert sequential_time(one.tasks, one.config) == one.total_time


@pytest.mark.parametrize("expr", EXPRS)
def test_ideal_memory(expr):
    tree = parallel(expr)
    s = simulate(tree, Config(t_mem=0))
    assert len(s.words) >= tree.height
    assert metrics(s).memory_time == 0


def test_no_operations():
    m = metrics(simulate(parallel("a")))
    assert (m.words, m.t1, m.tp, m.speedup, m.efficiency) == (0, 0, 0, None, None)


@pytest.mark.parametrize("expr, time", [("-a", 3), ("sin(x)", 6), ("a+1", 4), ("log(a, b)", 7)])
def test_single_operation(expr, time):
    s = simulate(parallel(expr))
    assert len(s.words) == 1 and s.total_time == time


def test_build_tasks_order_and_reads():
    tasks = build_tasks(parallel("(a+b)*c"), Config())
    assert [(t.op, t.reads, t.deps) for t in tasks] == [('+', 2, []), ('*', 2, [1])]
    assert [t.priority for t in tasks] == [3, 2]


def test_function_time_override():
    config = Config(times=parse_times("sqrt=6"))
    assert simulate(parallel("sqrt(x)"), config).total_time == 1 + 6 + 1
    assert simulate(parallel("sin(x)"), config).total_time == 1 + 4 + 1


def test_parse_times():
    times = parse_times("+=2, *=3")
    assert times['+'] == 2 and times['*'] == 3 and times['/'] == DEFAULT_TIMES['/']


def test_timeline_matches_example():
    memory, procs = timeline(simulate(parallel("a*b+c*d")))
    assert "".join(memory) == "RRRR..WWRR.W"
    assert "".join(procs[0]) == "....**....+."
    assert "".join(procs[1]) == "....**......"


@pytest.mark.parametrize("n, text", [(1, "1 такт"), (3, "3 такти"), (9, "9 тактів"), (12, "12 тактів"), (21, "21 такт")])
def test_tacts_plural(n, text):
    assert tacts(n) == text


def test_cli_rejects_bad_values():
    import subprocess, sys
    for args in (["--procs", "0"], ["--top", "0"], ["--tmem", "-1"], ["--times", "*=x"]):
        r = subprocess.run([sys.executable, "main.py", "a+b", *args], capture_output=True, text=True)
        assert r.returncode == 2 and "Traceback" not in r.stderr
