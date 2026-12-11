"""SMELL-C1 violation: the threshold applies to methods too.

`InvoicePrinter.render` holds twelve steps against a limit of ten; being
inside a class does not exempt it, and `self` buys no discount. See
`compliant_class_method.py`.
"""

from typing import TypedDict


class LineItem(TypedDict):
    description: str
    quantity: int
    price: float


class InvoicePrinter:
    def __init__(self, company_name: str) -> None:
        self.company_name = company_name

    def render(self, items: list[LineItem]) -> str:
        header = f"Invoice from {self.company_name}"
        separator = "=" * len(header)
        amounts = [item["quantity"] * item["price"] for item in items]
        item_lines = [
            f"{item['description']}: {amount:.2f}"
            for item, amount in zip(items, amounts)
        ]
        subtotal = sum(amounts)
        tax = subtotal * 0.1
        total = subtotal + tax
        subtotal_line = f"Subtotal: {subtotal:.2f}"
        tax_line = f"Tax: {tax:.2f}"
        total_line = f"Total: {total:.2f}"
        summary_lines = [subtotal_line, tax_line, total_line]
        return "\n".join([header, separator, *item_lines, *summary_lines])
