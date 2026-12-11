"""Units whose path space is finite, or not, for the confirmation
claims."""


def clamp(value: int, low: int, high: int) -> int:
    """
    pre: low <= high
    post: low <= __return__ <= high
    """
    if value < low:
        return low
    if value > high:
        return high
    return value


def clamp_mutant(value: int, low: int, high: int) -> int:
    """
    pre: low <= high
    post: low <= __return__ <= high
    """
    if value < low:
        return low
    if value > high:
        return value
    return value


def total(items: list[int]) -> int:
    """
    post: __return__ >= 0
    """
    result = 0
    for item in items:
        if item > 0:
            result += item
    return result


def total_mutant(items: list[int]) -> int:
    """
    post: __return__ >= 0
    """
    result = 0
    for item in items:
        result += item
    return result


def total_bounded(items: list[int]) -> int:
    """
    pre: len(items) <= 3
    post: __return__ >= 0
    """
    result = 0
    for item in items:
        if item > 0:
            result += item
    return result
