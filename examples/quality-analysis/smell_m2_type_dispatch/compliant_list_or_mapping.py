"""SMELL-M2 compliant counterpart: one function per input type.

Applies T9 (type dispatch separation): the caller knows what it holds,
so it names the function for that type, and each function has one
behaviour.
"""


def mean_of_list(values: list[float]) -> float:
    return sum(values) / len(values)


def mean_of_mapping(values_by_name: dict[str, float]) -> float:
    return sum(values_by_name.values()) / len(values_by_name)
