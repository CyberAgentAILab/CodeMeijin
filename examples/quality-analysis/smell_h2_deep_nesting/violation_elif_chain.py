"""SMELL-H2 violation: an elif chain accumulates the earlier negations.

An `elif` is an `else` holding an `if`, so each branch is entered under
every earlier test's negation plus its own. Reaching `return
"restricted"` means holding "not public", "not internal", and
"confidential" — three facts, so the chain alone reports depth 3 with
nothing nested inside it. See `compliant_elif_chain.py`.
"""


def label_visibility(classification: str) -> str:
    if classification == "public":
        return "open"
    elif classification == "internal":
        return "staff only"
    elif classification == "confidential":
        return "restricted"
    return "unknown"
