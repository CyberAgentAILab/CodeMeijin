"""SMELL-C1 violation: flattened dispatch spends a step on every branch.

Each branch is a separate sibling `if`, so none of them encloses another
and the nesting depth stays at 1 — SMELL-H2 sees nothing here. What the
shape costs is steps: a guard and its `return` are two, so five codes
plus the fallback come to eleven against a limit of ten. The same
mapping written as `if`/`elif` would be reported for deep nesting
instead, because each `elif` adds the earlier tests' negations;
flattening trades that cost for this one. See
`compliant_multi_branch.py`, which pays neither.
"""


def describe_http_status(status_code: int) -> str:
    if status_code == 200:
        return "OK"
    if status_code == 201:
        return "Created"
    if status_code == 400:
        return "Bad Request"
    if status_code == 404:
        return "Not Found"
    if status_code == 500:
        return "Internal Server Error"
    return "Unknown Status"
