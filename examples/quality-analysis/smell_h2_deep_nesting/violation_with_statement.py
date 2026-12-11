"""SMELL-H2 violation: the `with` adds no level, but the three inside it
do.

with (transparent) -> for (1) -> if (2) -> if (3). Nothing decides
whether a `with` body runs, so it adds no condition for the reader to
carry; the loop and the two tests do. See `compliant_with_statement.py`,
where a guard clause removes one level (T3).
"""


def count_tagged_errors(log_path: str, tag: str) -> int:
    error_count = 0
    with open(log_path, encoding="utf-8") as log_file:
        for line in log_file:
            if "ERROR" in line:
                if tag in line:
                    error_count += 1
    return error_count
