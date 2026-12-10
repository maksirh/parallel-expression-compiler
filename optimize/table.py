from tree.node import strip_parens
from sim.config import Config
from sim.vliw import simulate, DURATION
from optimize.candidates import evaluate_all, optimal
from optimize.score import evaluate, original_t1, sort_key, BALANCED, AS_IS
from optimize.search import search


def fmt(x):
    return "—" if x is None else f"{x:.2f}"


def expr(tree, limit=None):
    s = strip_parens(tree.to_expr())
    return s if limit is None or len(s) <= limit else s[:limit - 1] + "…"


def print_rows(rows, top=10):
    best = {id(r) for r in optimal(rows)}
    shown = rows[:top]
    width = max(len("Дерево"), *(len(expr(r.tree, 60)) for r in shown))
    print(f"\n{'№':>4}  {'Джерело':<10}  {'Вид':<4}  {'Стратегія':<9}  {'Дерево':<{width}}"
          f"{'Вис.':>5}{'Оп.':>4}{'Слів':>5}{'T1':>5}{'Tp':>5}{'K':>6}{'E':>6}{'K*':>6}{'E*':>6}")
    for i, r in enumerate(shown, start=1):
        mark = "★" if id(r) in best else " "
        print(f"{mark}{i:>3}  {r.source:<10}  {r.tree_kind:<4}  {r.strategy:<9}  {expr(r.tree, 60):<{width}}"
              f"{r.height:>5}{r.ops:>4}{r.words:>5}{r.t1:>5}{r.tp:>5}"
              f"{fmt(r.k):>6}{fmt(r.e):>6}{fmt(r.k_star):>6}{fmt(r.e_star):>6}")
    if len(rows) > top:
        print(f"... ще {len(rows) - top} (ключ --top N)")


def baseline(original, config):
    return evaluate(original, 'початковий', BALANCED, DURATION, config, original_t1(original, config))


def print_summary(best, base, count):
    print(f"\nОптимальна форма: {expr(best.tree)}   ({best.source}, дерево {best.tree_kind}, стратегія {best.strategy})")
    if count > 1:
        print(f"Оптимальних варіантів з таким самим Tp: {count}")
    print(f"Tp = {best.tp} (дерево ЛР2 початкового виразу: {base.tp}), K* = {fmt(best.k_star)}, E* = {fmt(best.e_star)}")
    if base.tp:
        gain = base.tp - best.tp
        print(f"Виграш відносно ЛР2: {gain} тактів ({100 * gain / base.tp:.0f} %)")


def print_search(result, full_forms, full_best):
    print(f"\nНаправлений пошук:")
    print(f"{'Крок':>4}  {'Оцінено':>7}  {'Найкращий Tp':>12}  Форма")
    for s in result.steps:
        note = "" if s.improved or s.number == 0 else "  — покращення немає"
        print(f"{s.number:>4}  {s.evaluated:>7}  {s.best.tp:>12}  {expr(s.best.tree, 60)}{note}")
    same = "той самий" if result.best.tp == full_best.tp else ("кращий" if result.best.tp < full_best.tp else "гірший")
    print(f"Оцінено форм: {result.evaluated} (повний перебір у межах --max-forms: {full_forms}), "
          f"результат {same}: Tp = {result.best.tp}")


def solve(original, config, max_forms=50, beam=5, depth=8, patience=2):
    rows, forms, evaluated = evaluate_all(original, config, max_forms)
    result = search(original, config, beam, depth, patience)
    best = min([rows[0], result.best], key=sort_key)
    return rows, forms, evaluated, result, best


STUDY = [(2, 0), (2, 1), (2, 2), (1, 1), (4, 1), (4, 0)]


def print_study(original, config, max_forms=50, beam=5, depth=8, patience=2):
    print(f"\nЗалежність оптимальної форми від параметрів системи:")
    print(f"{'Параметри':<16}  {'Tp':>4}  {'K*':>5}  {'Оп.':>3}  Оптимальна форма")
    for p, t_mem in STUDY:
        cfg = Config(p, config.memory_banks, t_mem, dict(config.times))
        best = solve(original, cfg, max_forms, beam, depth, patience)[-1]
        print(f"{f'p={p}, t_mem={t_mem}':<16}  {best.tp:>4}  {fmt(best.k_star):>5}  {best.ops:>3}  {expr(best.tree, 70)}")
