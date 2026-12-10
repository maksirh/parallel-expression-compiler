from dataclasses import dataclass


def sequential_time(tasks, config) -> int:
    return sum((t.reads + 1) * config.t_mem + t.duration for t in tasks)


@dataclass
class Metrics:
    t1: int
    tp: int
    speedup: float
    efficiency: float
    words: int
    memory_time: int
    compute_time: int
    sequential_compute: int


def metrics(schedule) -> Metrics:
    config, tasks = schedule.config, schedule.tasks
    t1, tp = sequential_time(tasks, config), schedule.total_time
    speedup = t1 / tp if tp else None
    return Metrics(
        t1=t1,
        tp=tp,
        speedup=speedup,
        efficiency=speedup / config.processors if speedup is not None else None,
        words=len(schedule.words),
        memory_time=sum((t.reads + 1) * config.t_mem for t in tasks),
        compute_time=sum(w.compute_time for w in schedule.words),
        sequential_compute=sum(t.duration for t in tasks),
    )
