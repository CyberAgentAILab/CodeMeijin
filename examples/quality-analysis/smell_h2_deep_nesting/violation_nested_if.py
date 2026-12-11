"""SMELL-H2 violation: three nested if statements.

Each `if` encloses the next, so `return 25.0` is reached only when all
three tests held and the reader must carry every one of them — the
nesting depth reaches 3. See `compliant_nested_if.py` for the
early-return rewrite (T3), where deciding each condition at the top
level leaves nothing enclosing the result.
"""


def classify_shipping_cost(
    weight: float, destination: str, express: bool
) -> float:
    if weight > 0:
        if destination == "domestic":
            if express:
                return 25.0
            return 10.0
        return 40.0
    return 0.0
