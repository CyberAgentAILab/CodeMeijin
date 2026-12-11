"""SMELL-C1 compliant counterpart: the closure becomes two utilities.

Applies T1 (long function decomposition). Hoisting `format_address` out
of `build_shipping_label` and splitting it leaves the orchestrator at
the same three steps it always had — a call costs one step just as the
`def` did — and puts each half of the address formatting inside its own
budget, where it is independently testable.
"""

from typing import NamedTuple


class Order(NamedTuple):
    recipient: str
    street: str
    city: str
    postal_code: str
    country: str


def format_address_lines(order: Order) -> str:
    locality = f"{order.city.title()} {order.postal_code.upper()}"
    lines = [
        order.recipient.title(),
        order.street.title(),
        locality,
        order.country.upper(),
    ]
    return "\n".join(lines)


def rule_off(block: str) -> str:
    ruled = f"{block}\n{'-' * 24}"
    return ruled.rstrip()


def build_shipping_label(order: Order) -> str:
    lines = format_address_lines(order)
    address = rule_off(lines)
    return f"SHIP TO:\n{address}"
