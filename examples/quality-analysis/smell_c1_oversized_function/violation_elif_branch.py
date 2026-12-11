"""SMELL-C1 violation: an `elif` is an `if` inside an `else`, so it
costs one.

Python gives `elif` a nested `ast.If` node, which is what makes the
three-way choice in `format_alert` cost five steps where a two-way
`if`/`else` costs three: the `else` clause is free, and the test it
holds is not. Those five and the six that follow come to eleven against
a limit of ten. One more `elif` would cross SMELL-H2's threshold as
well, because each branch carries every earlier test's negation — which
is why the corpus pins the statement cost of `elif` at two tests, where
the depth is still 2. See `compliant_elif_branch.py`.
"""


def format_alert(level: str, message: str) -> str:
    if level == "critical":
        prefix = "!!!"
    elif level == "warning":
        prefix = "!"
    else:
        prefix = "-"
    stamped = f"{prefix} {message}"
    trimmed = stamped.strip()
    padded = trimmed.ljust(72)
    boxed = f"| {padded} |"
    border = "-" * len(boxed)
    return "\n".join([border, boxed, border])
