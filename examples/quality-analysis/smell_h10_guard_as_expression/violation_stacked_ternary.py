"""SMELL-H10 violation: a conditional expression nested inside another
one.

Chained ternaries force the reader to evaluate the branches inside-out.
See `compliant_stacked_ternary.py` for the early-return rewrite (T16).
"""

LOW_BATTERY_PERCENTAGE = 20


def describe_battery_level(percentage: int) -> str:
    return (
        "empty"
        if percentage == 0
        else ("low" if percentage < LOW_BATTERY_PERCENTAGE else "charged")
    )
