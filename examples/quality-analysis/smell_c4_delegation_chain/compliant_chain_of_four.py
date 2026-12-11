"""SMELL-C4 compliant counterpart: the delegators are deleted.

Applies T4 (call chain flattening): `archive_daily_logs` stamps the
lines and calls the single working utility directly — the two
pass-through functions added no behavior worth keeping.
"""


def stamp_log_lines(log_lines: list[str]) -> list[str]:
    return [f"log: {line}" for line in log_lines]


def write_log_lines(lines: list[str]) -> int:
    joined = "\n".join(lines)
    return len(joined)


def archive_daily_logs(log_lines: list[str]) -> int:
    stamped = stamp_log_lines(log_lines)
    return write_log_lines(stamped)
