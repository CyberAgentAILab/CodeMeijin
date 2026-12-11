"""SMELL-H3 compliant counterpart: one name for each meaning.

Applies T7 (variable purpose drift fix): the subtotal, the tax and the
total each get a name that says which of the three it is.
"""

TAX_RATE = 0.1


def order_total(unit_price: float, quantity: int) -> float:
    subtotal = unit_price * quantity
    tax = subtotal * TAX_RATE
    total = subtotal + tax
    return total
