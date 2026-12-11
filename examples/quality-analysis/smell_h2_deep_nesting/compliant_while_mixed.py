"""SMELL-H2 compliant counterpart: the inner levels collapse.

Applies T3 (deep nesting flattening): `list.extend` replaces the
emptiness check and the inner loop in one statement, leaving a single
level of nesting.
"""


def drain_task_batches(batches: list[list[str]]) -> list[str]:
    completed = []
    while batches:
        batch = batches.pop(0)
        completed.extend(batch)
    return completed
