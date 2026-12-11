"""SMELL-M5 compliant counterpart: the verb names the exact operation.

`collapse_whitespace` tells the reader what comes back without the body.
"""


def collapse_whitespace(text: str) -> str:
    return " ".join(text.split())
