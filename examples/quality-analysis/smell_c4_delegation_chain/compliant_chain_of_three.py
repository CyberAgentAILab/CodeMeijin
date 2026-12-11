"""SMELL-C4 compliant counterpart: one orchestrator, direct calls.

Applies T4 (call chain flattening): the pure delegator is gone;
`send_welcome_message` calls the working utilities directly and the
data flow is visible through named intermediates.
"""

from typing import NamedTuple


class MessagePayload(NamedTuple):
    """The recipient and subject carried through receipt formatting.

    Example:
        >>> MessagePayload("reader@example.com", "Welcome").subject
        'Welcome'
    """

    recipient: str
    subject: str


def build_message_payload(recipient: str, subject: str) -> MessagePayload:
    """Store the recipient and subject of a message.

    Example:
        >>> message = build_message_payload("a@example.com", "Welcome")
        >>> message.recipient
        'a@example.com'
    """
    return MessagePayload(recipient=recipient, subject=subject)


def format_delivery_receipt(payload: MessagePayload) -> str:
    """Name the message subject and recipient in the receipt.

    Example:
        >>> message = MessagePayload("a@example.com", "Hello")
        >>> format_delivery_receipt(message)
        "sent 'Hello' to a@example.com"
    """
    receipt = f"sent '{payload.subject}' to {payload.recipient}"
    return receipt


def send_welcome_message(user_email: str) -> str:
    subject = "Welcome aboard!"
    payload = build_message_payload(user_email, subject)
    return format_delivery_receipt(payload)
