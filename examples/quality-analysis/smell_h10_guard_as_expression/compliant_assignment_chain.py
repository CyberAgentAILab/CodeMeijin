"""SMELL-H10 compliant counterpart: each branch returns its value
directly.

Applies T16 (guard expression to early returns): with aggressive early
returns no `elif`/`else` is needed, and the intermediate variable
disappears.
"""

FREEZING_POINT_CELSIUS = 0.0
COMFORT_LIMIT_CELSIUS = 25.0


def classify_temperature(celsius: float) -> str:
    if celsius < FREEZING_POINT_CELSIUS:
        return "freezing"
    if celsius < COMFORT_LIMIT_CELSIUS:
        return "moderate"
    return "hot"
