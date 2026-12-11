"""SMELL-H2 compliant counterpart: a name discharges the conjunction.

`holds_string_first` summarizes the three propositions, so its caller
holds one fact instead of three and reports depth 1. The predicate
itself reports 0: its conjunction is consumed by the `return` rather
than held across a block, which is why a compound expression is free as
a result and costly as a gate.

The guard narrows to `list[object]` rather than `list[str]`, because
that is all three propositions establish: the first element is a string,
but nothing was checked about the rest. Claiming `list[str]` would let a
caller read any later element as a string, so the element is converted
at the one place it is used instead.

`skip_unusable` shows the other half of the rule, and the half most
often misread: the `or` charges **one**, not two. Reaching `return ""`
you know only that the candidate is unusable — which of the two
disqualifications fired is unknowable, because `or` short-circuits and
the second test may never have run.
"""

from typing import TypeGuard


def holds_string_first(candidate: object) -> TypeGuard[list[object]]:
    return (
        isinstance(candidate, list)
        and bool(candidate)
        and isinstance(candidate[0], str)
    )


def first_label(candidate: object) -> str:
    if holds_string_first(candidate):
        return str(candidate[0])
    return ""


def skip_unusable(candidate: object) -> str:
    if not isinstance(candidate, list) or not candidate:
        return ""
    return str(candidate[0])
