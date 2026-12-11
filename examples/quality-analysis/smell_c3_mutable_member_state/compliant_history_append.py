"""SMELL-C3 compliant counterpart: enqueueing returns a new list.

Applies T5 (member variable elimination): enqueueing is a pure function
from (pending jobs, new job) to a new job list, so the caller holds the
only state and two call sites can never interfere through a shared
instance.
"""


def enqueue_job(pending_jobs: list[str], job_name: str) -> list[str]:
    return [*pending_jobs, job_name]
