"""SMELL-H4 compliant counterpart: one function per responsibility.

Applies T1 (long function decomposition): rejecting an address and
rewriting it are separate functions, and a caller composes them.
"""


def reject_malformed_email(email: str) -> None:
    if "@" not in email:
        raise ValueError(f"not an email address: {email!r}")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def accepted_email(email: str) -> str:
    reject_malformed_email(email)
    return normalize_email(email)
