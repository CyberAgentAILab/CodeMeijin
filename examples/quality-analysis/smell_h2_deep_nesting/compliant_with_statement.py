"""SMELL-H2 compliant counterpart: a guard clause removes one level.

Applies T3 (deep nesting flattening): `if "ERROR" not in line: continue`
encloses only its own `continue`, so the tag test is entered at the
loop's level instead of inside it — for (1) -> if (2). The `with` adds
nothing either: if it did, this file would still be reported at depth 3.
"""


def count_tagged_errors(log_path: str, tag: str) -> int:
    error_count = 0
    with open(log_path, encoding="utf-8") as log_file:
        for line in log_file:
            if "ERROR" not in line:
                continue
            if tag in line:
                error_count += 1
    return error_count
