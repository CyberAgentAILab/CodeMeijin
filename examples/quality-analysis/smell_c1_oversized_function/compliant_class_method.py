"""SMELL-C1 compliant counterpart: the method orchestrates utilities.

Applies T1 (long function decomposition): line formatting and totals
live in module-level utilities that need no instance state, and the
method only combines their results with the state it owns.
"""

from typing import NamedTuple, TypedDict


class LineItem(TypedDict):
    description: str
    quantity: int
    price: float


class InvoiceTotals(NamedTuple):
    """The invoice amounts before tax, for tax, and after tax.

    Example:
        >>> InvoiceTotals(subtotal=20.0, tax=2.0, total=22.0).total
        22.0
    """

    subtotal: float
    tax: float
    total: float


def format_item_lines(items: list[LineItem]) -> list[str]:
    return [
        f"{item['description']}: {item['quantity'] * item['price']:.2f}"
        for item in items
    ]


def compute_invoice_totals(items: list[LineItem]) -> InvoiceTotals:
    """Calculate the subtotal, tax, and total for the invoice items.

    Example:
        >>> compute_invoice_totals([])
        InvoiceTotals(subtotal=0, tax=0.0, total=0.0)
    """
    subtotal = sum(item["quantity"] * item["price"] for item in items)
    tax = subtotal * 0.1
    return InvoiceTotals(subtotal=subtotal, tax=tax, total=subtotal + tax)


def format_total_lines(totals: InvoiceTotals) -> list[str]:
    """Format each invoice amount with two decimal places.

    Example:
        >>> format_total_lines(InvoiceTotals(20.0, 2.0, 22.0))
        ['Subtotal: 20.00', 'Tax: 2.00', 'Total: 22.00']
    """
    return [
        f"Subtotal: {totals.subtotal:.2f}",
        f"Tax: {totals.tax:.2f}",
        f"Total: {totals.total:.2f}",
    ]


class InvoicePrinter:
    def __init__(self, company_name: str) -> None:
        self.company_name = company_name

    def render(self, items: list[LineItem]) -> str:
        header = f"Invoice from {self.company_name}"
        item_lines = format_item_lines(items)
        totals = compute_invoice_totals(items)
        total_lines = format_total_lines(totals)
        return "\n".join(
            [header, "=" * len(header), *item_lines, *total_lines]
        )
