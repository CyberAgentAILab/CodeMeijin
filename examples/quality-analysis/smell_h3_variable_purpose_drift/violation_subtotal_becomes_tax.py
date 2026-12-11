"""SMELL-H3 violation: one name holds a subtotal, a tax, then a total.

`amount` keeps one type, so a type checker accepts every line, but its
meaning changes twice: a reader must know which line they are on to
know which of the three amounts it holds. See
`compliant_subtotal_becomes_tax.py` for one name per meaning (T7).
"""

TAX_RATE = 0.1


def order_total(unit_price: float, quantity: int) -> float:
    amount = unit_price * quantity
    amount = amount * TAX_RATE
    amount = unit_price * quantity + amount
    return amount
