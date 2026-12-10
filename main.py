import argparse
import sys

from parser.parser import analyze
from tree.builder import build_tree
from tree.balance import balance
from tree.evaluate import equivalent

OPTIONS = ('-h', '--help', '--until', '--demo')

DEMO = [
    "a+b+c+d+e+f+g+h",
    "a-b-c-d-e-f",
    "a/b/c/d/e/f",
    "(a+b)+c/d+g+(k/l+m+n)",
    "a+b+c*d*e*f",
    "a-b-c-d+e*f*g*h",
    "-a-b-c",
    "sin(a+b+c+d)*x*y",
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


def lab2(tokens):
    header("ЛР2: дерево паралельної форми")
    try:
        original = build_tree(tokens)
    except ValueError as e:
        print(f"Помилка: {e}")
        return None
    parallel = balance(original)

    show_tree("Звичайне дерево", original)
    show_tree("Паралельна форма", parallel)

    print(f"\n{'':22}{'звичайне':>10}{'паралельне':>12}")
    print(f"{'Висота (ярусів)':22}{original.height:>10}{parallel.height:>12}")
    print(f"{'Ширина':22}{original.width:>10}{parallel.width:>12}")
    print(f"{'Кількість операцій':22}{op_count(original):>10}{op_count(parallel):>12}")
    print(f"Еквівалентність: {'так' if equivalent(original, parallel) else 'НІ'}")
    return parallel


def run(expr, until):
    print("=" * 60)
    print(f"Вираз: {expr}")
    print("=" * 60)

    tokens = lab1(expr)
    if tokens is None or until < 2:
        return
    lab2(tokens)


def split_argv(argv):
    opts, expr = [], []
    i = 0
    while i < len(argv):
        a = argv[i]
        name = a.split('=')[0]
        if name in OPTIONS:
            opts.append(a)
            if name == '--until' and '=' not in a and i + 1 < len(argv):
                i += 1
                opts.append(argv[i])
        elif a != '--':
            expr.append(a)
        i += 1
    return opts + ['--'] + expr


def main():
    ap = argparse.ArgumentParser(description="Розпаралелювання арифметичних виразів (ПЗКС)")
    ap.add_argument("expr", nargs="*", help="арифметичний вираз")
    ap.add_argument("--until", type=int, default=2, help="до якої лабораторної виконувати")
    ap.add_argument("--demo", action="store_true", help="набір прикладів")
    args = ap.parse_args(split_argv(sys.argv[1:]))

    if args.demo:
        exprs = DEMO
    elif args.expr:
        exprs = [" ".join(args.expr)]
    else:
        exprs = [input("Введіть вираз: ")]

    for expr in exprs:
        run(expr, args.until)


if __name__ == "__main__":
    main()