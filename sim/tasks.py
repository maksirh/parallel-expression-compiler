from dataclasses import dataclass

from tree.node import Node, NEG, FUNC


@dataclass
class Task:
    id: int
    node: Node
    op: str
    duration: int
    reads: int
    deps: list
    label: str
    parent: int = None
    priority: int = 0


def operand(child, task):
    return f"t{task.id}" if task else child.value


def make_label(node, ops):
    if node.kind == NEG:
        return f"-{ops[0]}"
    if node.kind == FUNC:
        return f"{node.value}({', '.join(ops)})"
    return f"{ops[0]} {node.value} {ops[1]}"


def build_tasks(tree, config):
    tasks = []

    def walk(node):
        if node.is_leaf:
            return None
        children = [c for c in (node.left, node.right) if c]
        child_tasks = [walk(c) for c in children]
        task = Task(
            id=len(tasks) + 1,
            node=node,
            op='neg' if node.kind == NEG else node.value,
            duration=config.op_time(node),
            reads=len(children),
            deps=[t.id for t in child_tasks if t],
            label=make_label(node, [operand(c, t) for c, t in zip(children, child_tasks)]),
        )
        for t in child_tasks:
            if t:
                t.parent = task.id
        tasks.append(task)
        return task

    walk(tree)
    by_id = {t.id: t for t in tasks}
    for t in reversed(tasks):
        t.priority = t.duration + (by_id[t.parent].priority if t.parent else 0)
    return tasks
