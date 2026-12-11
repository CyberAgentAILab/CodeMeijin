"""SMELL-H2 compliant counterpart: a continue guard removes one level.

Applies T3 (deep nesting flattening): `if not active: continue` encloses
only its own `continue`, so the tier test after it is entered at the
loop's level rather than inside it — for (1) -> if (2), where the nested
form reached 3. The guard is not exempted from counting; it simply has
nothing after it to enclose.
"""

from typing import TypedDict


class Customer(TypedDict):
    active: bool
    tier: str
    name: str


def collect_premium_names(customers: list[Customer]) -> list[str]:
    names = []
    for customer in customers:
        if not customer["active"]:
            continue
        if customer["tier"] == "premium":
            names.append(customer["name"])
    return names
