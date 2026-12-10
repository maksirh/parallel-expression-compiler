from dataclasses import dataclass
from typing import Optional

OP, NEG, FUNC, VAR, NUM = 'op', 'neg', 'func', 'var', 'num'


def strip_parens(s):
    return s[1:-1] if s.startswith('(') and s.endswith(')') else s


@dataclass
class Node:
    value: str
    left: Optional['Node'] = None
    right: Optional['Node'] = None
    kind: str = OP

    @property
    def is_leaf(self) -> bool:
        return self.left is None and self.right is None

    @property
    def height(self) -> int:
        if self.is_leaf:
            return 0
        left_h = self.left.height if self.left else 0
        right_h = self.right.height if self.right else 0
        return 1 + max(left_h, right_h)

    @property
    def width(self) -> int:
        return max((len(lvl) for lvl in self.get_levels()), default=0)

    def get_levels(self) -> list[list['Node']]:
        # ярус операції = 1 + максимальний ярус дітей; листки не враховуються
        levels = []

        def walk(node) -> int:
            if node.is_leaf:
                return 0
            h = 1 + max(walk(c) for c in (node.left, node.right) if c)
            while len(levels) < h:
                levels.append([])
            levels[h - 1].append(node)
            return h

        walk(self)
        return levels

    def to_expr(self) -> str:
        if self.is_leaf:
            return self.value
        if self.kind == FUNC:
            args = ", ".join(strip_parens(c.to_expr()) for c in (self.left, self.right) if c)
            return f"{self.value}({args})"
        if self.right is None:
            return f"(-{self.left.to_expr()})"
        return f"({self.left.to_expr()} {self.value} {self.right.to_expr()})"

    def label(self) -> str:
        return 'neg' if self.kind == NEG else self.value

    def pretty_print(self, prefix: str = "", is_left: bool = True, is_root: bool = True):
        if is_root:
            print(f"[{self.label()}]  (Висота: {self.height}, Ширина: {self.width})")
        else:
            connector = "├── " if is_left else "└── "
            print(f"{prefix}{connector}{self.label()}")

        child_prefix = "" if is_root else prefix + ("│   " if is_left else "    ")
        if self.left and self.right:
            self.left.pretty_print(child_prefix, is_left=True, is_root=False)
            self.right.pretty_print(child_prefix, is_left=False, is_root=False)
        elif self.left:
            self.left.pretty_print(child_prefix, is_left=False, is_root=False)

    def print_levels(self):
        for i, level in enumerate(self.get_levels(), start=1):
            ops = ", ".join(n.to_expr() for n in level)
            print(f"Ярус {i} ({len(level)} оп.): {ops}")


def canonical(node):
    if node.is_leaf:
        return node.value
    parts = [canonical(c) for c in (node.left, node.right) if c]
    if node.kind == OP and node.value in '+*':
        parts.sort()
    return f"{node.label()}({','.join(parts)})"


def var(name):        return Node(name, kind=VAR)
def num(value):       return Node(value, kind=NUM)
def op(o, l, r):      return Node(o, l, r, kind=OP)
def neg(x):           return Node('-', x, kind=NEG)
def func(name, arg, arg2=None):  return Node(name, arg, arg2, kind=FUNC)