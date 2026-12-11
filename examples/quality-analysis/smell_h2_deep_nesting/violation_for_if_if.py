"""SMELL-H2 violation: a loop plus two condition levels reaches depth 3.

Mixed statement kinds all count toward the same depth: for (1) ->
if (2) -> if (3). See `compliant_for_if_if.py` for the guard-clause
rewrite (T3).
"""

from typing import TypedDict


class Customer(TypedDict):
    active: bool
    tier: str
    name: str


def collect_premium_names(customers: list[Customer]) -> list[str]:
    names = []
    for customer in customers:
        if customer["active"]:
            if customer["tier"] == "premium":
                names.append(customer["name"])
    return names
