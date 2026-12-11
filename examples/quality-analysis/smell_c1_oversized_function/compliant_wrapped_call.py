"""SMELL-C1 compliant counterpart: wrapping is free, so the notice fits.

This file is the longer of the pair on the page and the smaller one in
the count. `compose_delivery_notice` holds eight steps — five paragraph
bindings, the list, the join, and the `return` — spread over more than
twenty physical lines, because a call the formatter split across several
lines is one statement. Nothing about the layout registers in the count:
the wrapping is absent from the rule rather than exempted by it.
"""


def compose_delivery_notice(
    recipient: str,
    order_id: str,
    carrier: str,
    tracking_number: str,
) -> str:
    greeting = f"Hello {recipient},"
    confirmation = (
        f"Your order {order_id} has left our warehouse "
        f"and is now with {carrier}."
    )
    tracking = "\n".join(
        [
            f"Carrier: {carrier}",
            f"Tracking number: {tracking_number}",
            f"Track it at https://example.invalid/track/{tracking_number}",
        ]
    )
    reassurance = (
        "Delivery usually completes within three business days "
        "of the carrier scan above."
    )
    closing = "\n".join(
        [
            "Thank you for shopping with us,",
            "The Fulfilment Team",
        ]
    )
    paragraphs = [greeting, confirmation, tracking, reassurance, closing]
    body = "\n\n".join(paragraphs)
    return body
