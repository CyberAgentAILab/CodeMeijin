"""SMELL-H2 violation: while -> if -> for reaches depth 3.

Three different constructs enclose the innermost statement, and each
charges the reader one fact regardless of its kind — a loop is not
counted differently from a conditional. See `compliant_while_mixed.py`.
"""


def drain_task_batches(batches: list[list[str]]) -> list[str]:
    completed = []
    while batches:
        batch = batches.pop(0)
        if batch:
            for task in batch:
                completed.append(task)
    return completed
