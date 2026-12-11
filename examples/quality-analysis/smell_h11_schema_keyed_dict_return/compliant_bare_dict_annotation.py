"""SMELL-H11 compliant counterpart: a mapping stays a dict, precisely
typed.

The keys of `tally_severities` are runtime data (whatever labels arrive)
and the values share one type, so a dict is the right shape — the fix is
the precise `dict[str, int]` annotation, not a record. This file pins
that homogeneous mapping annotations are endorsed and never reported.
"""


def tally_severities(severity_labels: list[str]) -> dict[str, int]:
    tally: dict[str, int] = {}
    for severity_label in severity_labels:
        tally[severity_label] = tally.get(severity_label, 0) + 1
    return tally
