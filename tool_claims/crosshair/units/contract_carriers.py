"""Units for what the search reads as a condition, and what counts as a
failure."""

import ast


def without_condition(x: int) -> int:
    if x == 918273:
        return -1
    return x


def parses_source(source: str) -> int:
    """
    post: True
    """
    return len(ast.parse(source).body)


def clamp_mutant_with_asserts(value: int, low: int, high: int) -> int:
    """The defect of ``path_space.clamp_mutant``, stated with plain
    asserts."""
    assert low <= high
    result = value
    if value < low:
        result = low
    assert low <= result <= high
    return result
