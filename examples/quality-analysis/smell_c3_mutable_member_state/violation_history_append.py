"""SMELL-C3 violation: mutating method call on a member.

``JobQueue.enqueue`` never assigns anything, but ``self.pending.append``
mutates the list created at construction just the same — the member's
contents depend on the full call history, not on construction. See
``compliant_history_append.py``.
"""


class JobQueue:
    def __init__(self) -> None:
        self.pending: list[str] = []

    def enqueue(self, job_name: str) -> None:
        self.pending.append(job_name)
