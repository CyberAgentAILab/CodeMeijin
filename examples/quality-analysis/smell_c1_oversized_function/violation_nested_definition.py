"""SMELL-C1 violation: a nested definition costs one, and is measured
too.

`build_shipping_label` reads as a three-step orchestrator because the
address formatting sits inside it: a nested `def` is one step to the
body that holds it, whatever the body of that `def` contains. The name
discharges the steps behind it exactly as a call to a function defined
elsewhere does. Those steps are not thereby forgiven — `format_address`
is measured on its own, and it holds eleven against a limit of ten, so
the report names `format_address` and not its host. See
`compliant_nested_definition.py`.
"""

from typing import NamedTuple


class Order(NamedTuple):
    recipient: str
    street: str
    city: str
    postal_code: str
    country: str


def build_shipping_label(order: Order) -> str:
    def format_address() -> str:
        recipient = order.recipient.title()
        street = order.street.title()
        city = order.city.title()
        postal_code = order.postal_code.upper()
        country = order.country.upper()
        locality = f"{city} {postal_code}"
        lines = [recipient, street, locality, country]
        block = "\n".join(lines)
        ruled = f"{block}\n{'-' * 24}"
        cleaned = ruled.rstrip()
        return cleaned

    address = format_address()
    return f"SHIP TO:\n{address}"
