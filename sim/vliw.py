from dataclasses import dataclass

from sim.config import Config
from sim.tasks import Task, build_tasks

DURATION, PRIORITY = 'duration', 'priority'


@dataclass
class Word:
    tasks: list
    read_time: int
    compute_time: int
    write_time: int
    start: int

    @property
    def time(self):
        return self.read_time + self.compute_time + self.write_time

    @property
    def end(self):
        return self.start + self.time


@dataclass
class Schedule:
    words: list
    tasks: list
    config: Config

    @property
    def total_time(self):
        return sum(w.time for w in self.words)


def pick(ready, config, strategy):
    ready = sorted(ready, key=lambda t: (-t.priority, t.id))
    word, rest = [ready[0]], ready[1:]
    while rest and len(word) < config.processors:
        if strategy == DURATION:
            partner = min(rest, key=lambda t: (abs(t.duration - word[0].duration), -t.priority, t.id))
        else:
            partner = rest[0]
        word.append(partner)
        rest.remove(partner)
    return word


def pack(tasks, config, strategy=DURATION):
    done, words, start = set(), [], 0
    while len(done) < len(tasks):
        ready = [t for t in tasks if t.id not in done and all(d in done for d in t.deps)]
        chosen = pick(ready, config, strategy)
        word = Word(
            tasks=chosen,
            read_time=sum(t.reads for t in chosen) * config.t_mem,
            compute_time=max(t.duration for t in chosen),
            write_time=len(chosen) * config.t_mem,
            start=start,
        )
        words.append(word)
        start = word.end
        done.update(t.id for t in chosen)
    return words


def simulate(tree, config=None, strategy=DURATION) -> Schedule:
    config = config or Config()
    tasks = build_tasks(tree, config)
    return Schedule(pack(tasks, config, strategy), tasks, config)
