from dataclasses import dataclass, field

from tree.node import NEG, FUNC

DEFAULT_TIMES = {'+': 1, '-': 1, '*': 2, '/': 4, 'neg': 1, 'func': 4}


@dataclass
class Config:
    processors: int = 2
    memory_banks: int = 1
    t_mem: int = 1
    times: dict = field(default_factory=lambda: dict(DEFAULT_TIMES))

    def op_time(self, node) -> int:
        if node.kind == NEG:
            return self.times['neg']
        if node.kind == FUNC:
            return self.times.get(node.value, self.times['func'])
        return self.times[node.value]


def parse_times(text):
    times = dict(DEFAULT_TIMES)
    for part in text.split(','):
        if part.strip():
            name, value = part.rsplit('=', 1)
            times[name.strip()] = int(value)
    return times
