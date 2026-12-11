"""SMELL-H10 compliant counterpart: the chained branches become early
returns.

Applies T16 (guard expression to early returns). `assign_grade` pins the
endorsed form: a *single* value-mapping ternary with no guard predicate
is fine and is never reported.
"""

LOW_BATTERY_PERCENTAGE = 20
PASSING_SCORE = 80


def describe_battery_level(percentage: int) -> str:
    if percentage == 0:
        return "empty"
    if percentage < LOW_BATTERY_PERCENTAGE:
        return "low"
    return "charged"


def assign_grade(score: int) -> str:
    return "A" if score > PASSING_SCORE else "B"
