"""SMELL-M2 violation: `isinstance` selects the behaviour.

`mean_of` takes a list or a mapping and branches on which it received,
so every caller and every test must know both branches. See
`compliant_list_or_mapping.py` for one function per input type (T9).
"""


def mean_of(values: list[float] | dict[str, float]) -> float:
    if isinstance(values, dict):
        return sum(values.values()) / len(values)
    return sum(values) / len(values)
