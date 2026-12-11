"""SMELL-C4 violation: three project-level calls before actual work.

`send_welcome_message` -> `deliver_message` -> `transmit_message`.
`deliver_message` is a pure delegator — its body is a single
`return other(...)` that adds no value. See
`compliant_chain_of_three.py` for the flattening (T4).
"""


def send_welcome_message(user_email: str) -> str:
    subject = "Welcome aboard!"
    return deliver_message(user_email, subject)


def deliver_message(recipient: str, subject: str) -> str:
    return transmit_message(recipient, subject)


def transmit_message(recipient: str, subject: str) -> str:
    payload = {"to": recipient, "subject": subject}
    return f"sent '{payload['subject']}' to {payload['to']}"
