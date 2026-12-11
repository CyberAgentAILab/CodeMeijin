"""SMELL-H2 compliant counterpart: a mapping replaces the chain.

The branches tested one value against constants, which is data rather
than control flow. As a dict lookup nothing encloses the result at all,
so the function reports depth 0 — the chain's cost was the negations it
carried, and a lookup carries none. Sequential guards would work too:
each is entered under one fact, and none encloses the next.
"""

_VISIBILITY_LABELS: dict[str, str] = {
    "public": "open",
    "internal": "staff only",
    "confidential": "restricted",
}


def label_visibility(classification: str) -> str:
    return _VISIBILITY_LABELS.get(classification, "unknown")
