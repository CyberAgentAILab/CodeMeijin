"""SMELL-H2 violation: one `and` test can be three levels on its own.

Every conjunct of an `and` is available to the body, and this body uses
all three: it is a list, it is non-empty, and its first element is a
string. So `return payload[0]` is entered under three facts and reports
depth 3, without a single indented block inside it. An `or` in the same
position would cost one instead, because short-circuiting leaves the
reader unable to tell which side fired — see
`compliant_compound_condition.py`, whose second function pins that half
of the rule.
"""


def first_label(payload: object) -> str:
    if isinstance(payload, list) and payload and isinstance(payload[0], str):
        return payload[0]
    return ""
