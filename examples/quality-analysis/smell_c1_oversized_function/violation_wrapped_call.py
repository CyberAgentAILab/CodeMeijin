"""SMELL-C1 violation: the steps are real, however compactly they are
set.

`compose_delivery_notice` names every fragment of the notice on its own
line and holds twelve steps against a limit of ten. It occupies fewer
physical lines than the compliant version in
`compliant_wrapped_call.py`, which holds eight: what the count measures
is how many things the reader walks, not how much of the page they
occupy. The fix is T1 (long function decomposition) — or, as the
counterpart shows, composing the fragments in place.
"""


def compose_delivery_notice(
    recipient: str, order_id: str, carrier: str, tracking_number: str
) -> str:
    greeting = f"Hello {recipient},"
    departure = f"Your order {order_id} has left our warehouse."
    handover = f"It is now with {carrier}."
    confirmation = " ".join([departure, handover])
    carrier_line = f"Carrier: {carrier}"
    tracking_line = f"Tracking number: {tracking_number}"
    link_line = f"Track it at https://example.invalid/track/{tracking_number}"
    tracking = "\n".join([carrier_line, tracking_line, link_line])
    reassurance = "Delivery usually completes within three business days."
    closing = "Thank you for shopping with us,\nThe Fulfilment Team"
    paragraphs = [greeting, confirmation, tracking, reassurance, closing]
    return "\n\n".join(paragraphs)
