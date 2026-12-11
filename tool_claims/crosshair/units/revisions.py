"""Two revisions of one function each, for the revision-comparison
claims."""


def magnitude_before(x: int) -> int:
    return abs(x)


def magnitude_with_special_case(x: int) -> int:
    if x == 918273:
        return 0
    return abs(x)


def magnitude_rewritten(x: int) -> int:
    return x if x >= 0 else -x
