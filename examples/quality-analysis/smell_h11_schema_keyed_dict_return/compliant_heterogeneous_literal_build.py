"""SMELL-H11 compliant counterpart: the hand-written schema becomes a
record.

Applies T17 (schema-keyed dict to record conversion): the four fields
the dict literal spelled out move into a `NamedTuple`, so the shape
lives in the signature instead of a hidden protocol in the body.
"""

from typing import NamedTuple


class JobReport(NamedTuple):
    schema_version: int
    status: str
    finished: int
    failed: int


def job_report(finished_jobs: list[str], failed_jobs: list[str]) -> JobReport:
    return JobReport(2, "complete", len(finished_jobs), len(failed_jobs))
