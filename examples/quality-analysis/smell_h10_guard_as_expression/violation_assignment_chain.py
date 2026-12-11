"""SMELL-H10 violation: if/elif/else assigns one variable, then returns
it.

Every branch only feeds `label`, which the function returns immediately
— the `get_value` anti-pattern from the Aggressive Early Returns
principle. See `compliant_assignment_chain.py` for the early-return
rewrite (T16).
"""

FREEZING_POINT_CELSIUS = 0.0
COMFORT_LIMIT_CELSIUS = 25.0


def classify_temperature(celsius: float) -> str:
    if celsius < FREEZING_POINT_CELSIUS:
        label = "freezing"
    elif celsius < COMFORT_LIMIT_CELSIUS:
        label = "moderate"
    else:
        label = "hot"
    return label
