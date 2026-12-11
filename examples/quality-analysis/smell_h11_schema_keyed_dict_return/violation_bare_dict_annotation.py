"""SMELL-H11 violation: a bare `dict` annotation carries zero shape.

`tally_severities` builds a genuine mapping — its keys are runtime data
— but the bare `dict` annotation hides both the key and value types, so
the detector cannot tell it from a schema-keyed dict and callers cannot
either. The fix is not a record here: it is the precise mapping
annotation. See `compliant_bare_dict_annotation.py`.
"""


def tally_severities(severity_labels: list[str]) -> dict:  # type: ignore[type-arg]
    tally: dict[str, int] = {}
    for severity_label in severity_labels:
        tally[severity_label] = tally.get(severity_label, 0) + 1
    return tally
