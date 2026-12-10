import argparse
import sys

from parser.parser import analyze
from tree.builder import build_tree
from tree.balance import balance
from tree.evaluate import equivalent
from tree.node import strip_parens
from transforms import commutative, distributive
from sim.config import Config, parse_times
from sim.vliw import simulate
from sim.metrics import metrics
from sim.gantt import print_tasks, print_words, print_timeline, print_metrics, print_compare
from optimize.candidates import optimal
from optimize.table import print_rows, print_summary, print_search, print_study, baseline, solve

OPTIONS = ('-h', '--help', '--until', '--demo', '--max-forms', '--procs', '--tmem', '--times', '--compare',
           '--top', '--beam', '--depth', '--study')
VALUE_OPTIONS = ('--until', '--max-forms', '--procs', '--tmem', '--times', '--top', '--beam', '--depth')

DEMO = [
    "a+b+c+d+e+f+g+h",
    "a-b-c-d-e-f",
    "a/b/c/d/e/f",
    "(a+b)+c/d+g+(k/l+m+n)",
    "a+b+c*d*e*f",
    "a-b-c-d+e*f*g*h",
    "-a-b-c",
    "sin(a+b+c+d)*x*y",
    "a*b*c+d+e",
    "a*b+a*c+a*d",
    "a*b*c+a*b*d",
    "a*b+c*d+e/f+g/h",
    "a*b+a*c+a*d+a*e",
    "x*(a+b)+y*(a+b)",
    "a++b*(c",
]


def header(title):
    print(f"\n--- {title} ---")


def lab1(expr):
    header("ЛР1: лексичний та синтаксичний аналіз")
    tokens, errors = analyze(expr)
    print("Лексеми:", " ".join(t.value for t in tokens))
    if not errors:
        print("Вираз коректний")
        return tokens
    print(f"  {expr}")
    for pos, msg in errors:
        print(f"  {' ' * pos}^ [поз. {pos}] {msg}")
    print(f"Всього помилок: {len(errors)}")
    return None


def show_tree(title, tree):
    print(f"\n{title}: {tree.to_expr()}")
    tree.pretty_print()
    tree.print_levels()


def op_count(tree):
    return sum(len(level) for level in tree.get_levels())


def lab2(original):
    header("ЛР2: дерево паралельної форми")
    parallel = balance(original)

    show_tree("Звичайне дерево", original)
    show_tree("Паралельна форма", parallel)

    print(f"\n{'':22}{'звичайне':>10}{'паралельне':>12}")
    print(f"{'Висота (ярусів)':22}{original.height:>10}{parallel.height:>12}")
    print(f"{'Ширина':22}{original.width:>10}{parallel.width:>12}")
    print(f"{'Кількість операцій':22}{op_count(original):>10}{op_count(parallel):>12}")
    print(f"Еквівалентність: {'так' if equivalent(original, parallel) else 'НІ'}")
    return parallel


def show_forms(original, forms, max_forms):
    width = max(len("Форма"), *(len(strip_parens(f.to_expr())) for f in forms))
    print(f"{'№':>3}  {'Форма':<{width}}  {'Висота (зліва направо)':>22}  {'Висота ЛР2':>10}  {'Ширина ЛР2':>10}  {'Операцій':>8}  Екв.")
    for i, form in enumerate(forms, start=1):
        parallel = balance(form)
        eq = 'так' if equivalent(original, form) else 'НІ'
        print(f"{i:>3}  {strip_parens(form.to_expr()):<{width}}  {form.height:>22}  "
              f"{parallel.height:>10}  {parallel.width:>10}  {op_count(form):>8}  {eq}")
    limit = " (досягнуто ліміт)" if len(forms) >= max_forms else ""
    print(f"Всього форм: {len(forms)}{limit}")


def lab3(original, max_forms):
    header("ЛР3: комутативність")
    forms = commutative.forms(original, max_forms)
    show_forms(original, forms, max_forms)
    return forms


def lab4(original, max_forms):
    header("ЛР4: дистрибутивність (винесення спільного множника)")
    forms = distributive.forms(original, max_forms)
    show_forms(original, forms, max_forms)
    return forms


def show_schedule(schedule):
    print_tasks(schedule)
    print_words(schedule)
    if schedule.words:
        print_timeline(schedule)
    print_metrics(metrics(schedule))


def lab5(parallel, config, compare=False):
    header(f"ЛР5: модель VLIW-системи (процесорів: {config.processors}, банків пам'яті: {config.memory_banks}, t_mem = {config.t_mem})")
    schedule = simulate(parallel, config)
    show_schedule(schedule)
    if compare:
        print_compare(parallel, config)
    return schedule


def lab6(original, config, opts):
    header(f"ЛР6: вибір оптимальної форми (VLIW, p = {config.processors}, t_mem = {config.t_mem})")
    rows, forms, evaluated, result, best = solve(original, config, opts.max_forms, opts.beam, opts.depth)
    print(f"Форм: {forms}, оцінено кандидатів: {evaluated} (унікальних: {len(rows)})")
    print_rows(rows, opts.top)
    print_summary(best, baseline(original, config), len(optimal(rows)))
    print_search(result, forms, rows[0])
    print("\nВиконання оптимальної форми на VLIW (ЛР5):")
    show_schedule(simulate(best.tree, config, best.strategy))
    if opts.study:
        print_study(original, config, opts.max_forms, opts.beam, opts.depth)
    return best


def run(expr, until, max_forms=50, config=None, compare=False, opts=None):
    print("=" * 60)
    print(f"Вираз: {expr}")
    print("=" * 60)

    tokens = lab1(expr)
    if tokens is None or until < 2:
        return
    try:
        original = build_tree(tokens)
    except ValueError as e:
        print(f"Помилка: {e}")
        return
    parallel = lab2(original)
    if until >= 3:
        lab3(original, max_forms)
    if until >= 4:
        lab4(original, max_forms)
    if until >= 5:
        lab5(parallel, config or Config(), compare)
    if until >= 6:
        lab6(original, config or Config(), opts)


def split_argv(argv):
    opts, expr = [], []
    i = 0
    while i < len(argv):
        a = argv[i]
        name = a.split('=')[0]
        if name in OPTIONS:
            opts.append(a)
            if name in VALUE_OPTIONS and '=' not in a and i + 1 < len(argv):
                i += 1
                opts.append(argv[i])
        elif a != '--':
            expr.append(a)
        i += 1
    return opts + ['--'] + expr


def main():
    ap = argparse.ArgumentParser(description="Розпаралелювання арифметичних виразів (ПЗКС)")
    ap.add_argument("expr", nargs="*", help="арифметичний вираз")
    ap.add_argument("--until", type=int, default=6, help="до якої лабораторної виконувати")
    ap.add_argument("--demo", action="store_true", help="набір прикладів")
    ap.add_argument("--max-forms", type=int, default=50, help="найбільша кількість форм у ЛР3–4")
    ap.add_argument("--procs", type=int, default=2, help="кількість процесорів VLIW (ЛР5)")
    ap.add_argument("--tmem", type=int, default=1, help="час звернення до пам'яті, тактів (ЛР5)")
    ap.add_argument("--times", default="", help="час операцій, напр. \"+=1,-=1,*=2,/=4,func=4\" (ЛР5)")
    ap.add_argument("--compare", action="store_true", help="порівняти t_mem = 0, 1, 2 (ЛР5)")
    ap.add_argument("--top", type=int, default=10, help="скільки найкращих кандидатів показати (ЛР6)")
    ap.add_argument("--beam", type=int, default=5, help="ширина променя направленого пошуку (ЛР6)")
    ap.add_argument("--depth", type=int, default=8, help="глибина направленого пошуку (ЛР6)")
    ap.add_argument("--study", action="store_true", help="залежність оптимальної форми від p і t_mem (ЛР6)")
    args = ap.parse_args(split_argv(sys.argv[1:]))

    if args.demo:
        exprs = DEMO
    elif args.expr:
        exprs = [" ".join(args.expr)]
    else:
        exprs = [input("Введіть вираз: ")]

    for expr in exprs:
        config = Config(processors=args.procs, t_mem=args.tmem, times=parse_times(args.times))
        run(expr, args.until, args.max_forms, config, args.compare, args)


if __name__ == "__main__":
    main()