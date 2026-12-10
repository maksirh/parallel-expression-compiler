from sim.metrics import metrics
from sim.config import Config
from sim.vliw import simulate

SYMBOLS = {'neg': 'n'}


def symbol(task):
    if task.op in SYMBOLS:
        return SYMBOLS[task.op]
    return task.op if len(task.op) == 1 else 'f'


def tact_range(word):
    if word.time == 0:
        return "—"
    return f"{word.start + 1}–{word.end}" if word.time > 1 else str(word.end)


def print_tasks(schedule):
    print("Задачі:")
    for t in schedule.tasks:
        print(f"  t{t.id}: {t.label:<16} час {t.duration}, читань {t.reads}, пріоритет {t.priority}")


def print_words(schedule):
    p = schedule.config.processors
    procs = "".join(f"{f'Процесор {i + 1}':<18}" for i in range(p))
    print(f"\n{'Слово':>5}  {'Такти':<9}  {procs}{'Читання':>8}{'Обчисл.':>9}{'Запис':>7}{'Разом':>7}")
    for n, w in enumerate(schedule.words, start=1):
        cells = [f"t{t.id}: {t.label}" for t in w.tasks] + ["—"] * (p - len(w.tasks))
        cols = "".join(f"{c:<18}" for c in cells)
        print(f"{n:>5}  {tact_range(w):<9}  {cols}{w.read_time:>8}{w.compute_time:>9}{w.write_time:>7}{w.time:>7}")


def timeline(schedule):
    p, total = schedule.config.processors, schedule.total_time
    memory = ['.'] * total
    procs = [['.'] * total for _ in range(p)]
    for w in schedule.words:
        for i in range(w.read_time):
            memory[w.start + i] = 'R'
        compute_start = w.start + w.read_time
        for k, t in enumerate(w.tasks):
            for i in range(t.duration):
                procs[k][compute_start + i] = symbol(t)
        for i in range(w.write_time):
            memory[compute_start + w.compute_time + i] = 'W'
    return memory, procs


def print_timeline(schedule, width=30):
    memory, procs = timeline(schedule)
    rows = [("Пам'ять", memory)] + [(f"Процесор {i + 1}", row) for i, row in enumerate(procs)]
    for start in range(0, schedule.total_time, width):
        end = min(start + width, schedule.total_time)
        print()
        print(f"{'Такт':<11}" + "".join(f"{i + 1:>3}" for i in range(start, end)))
        for name, row in rows:
            print(f"{name:<11}" + "".join(f"{c:>3}" for c in row[start:end]))


def tacts(n):
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} такт"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} такти"
    return f"{n} тактів"


def fmt(x):
    return "—" if x is None else f"{x:.2f}"


def print_metrics(m):
    print(f"\nT1 = {m.t1}, Tp = {m.tp}, K = {fmt(m.speedup)}, E = {fmt(m.efficiency)}, слів: {m.words}")
    if m.tp:
        print(f"Пам'ять: {tacts(m.memory_time)} ({100 * m.memory_time / m.tp:.0f} %), "
              f"обчислення: {tacts(m.compute_time)} ({100 * m.compute_time / m.tp:.0f} %)")


def print_compare(tree, config, t_mems=(0, 1, 2)):
    print(f"\n{'Параметри':<22}{'Tp':>6}{'T1':>6}{'K':>7}{'E':>7}")
    for t_mem in t_mems:
        cfg = Config(config.processors, config.memory_banks, t_mem, dict(config.times))
        m = metrics(simulate(tree, cfg))
        name = f"t_mem={t_mem}" + (" (ідеальна)" if t_mem == 0 else "")
        print(f"{name:<22}{m.tp:>6}{m.t1:>6}{fmt(m.speedup):>7}{fmt(m.efficiency):>7}")
