"""SMELL-C4 violation: two consecutive pure delegators deepen the chain.

`archive_daily_logs` -> `store_logs` -> `persist_logs` ->
`write_log_lines`: a reader must open four functions to find the code
that does anything. See `compliant_chain_of_four.py`.
"""


def archive_daily_logs(log_lines: list[str]) -> int:
    stamped = [f"log: {line}" for line in log_lines]
    return store_logs(stamped)


def store_logs(lines: list[str]) -> int:
    return persist_logs(lines)


def persist_logs(lines: list[str]) -> int:
    return write_log_lines(lines)


def write_log_lines(lines: list[str]) -> int:
    joined = "\n".join(lines)
    return len(joined)
