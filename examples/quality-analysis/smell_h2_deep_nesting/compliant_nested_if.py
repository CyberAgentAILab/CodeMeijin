"""SMELL-H2 compliant counterpart: early returns flatten the branches.

Applies T3 (deep nesting flattening): each condition is decided at the
top level and returns immediately, so the maximum nesting depth is 1.
Negate the original comparison because NaN satisfies neither
``weight > 0`` nor ``weight <= 0``.

Example:
    >>> classify_shipping_cost(float("nan"), "domestic", False)
    0.0
"""


def classify_shipping_cost(
    weight: float, destination: str, express: bool
) -> float:
    if not (weight > 0):
        return 0.0
    if destination != "domestic":
        return 40.0
    if express:
        return 25.0
    return 10.0
