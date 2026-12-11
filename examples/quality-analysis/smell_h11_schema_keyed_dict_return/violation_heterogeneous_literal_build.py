"""SMELL-H11 violation: an unannotated function spells out its schema.

`job_report` has no return annotation, but the returned literal
hard-codes every key and mixes value types (a string and numbers) — the
author wrote the schema by hand, so the keys were never runtime data.
See `compliant_heterogeneous_literal_build.py` for the record rewrite
(T17).
"""


def job_report(finished_jobs, failed_jobs):  # type: ignore[no-untyped-def]
    return {
        "schema_version": 2,
        "status": "complete",
        "finished": len(finished_jobs),
        "failed": len(failed_jobs),
    }
