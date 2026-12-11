"""SMELL-M2 violation: a parser with two kinds of result.

`parse_port` takes an uninspected value, but answers `int` or `None`,
so every caller must handle both. See
`compliant_parser_two_results.py`, which returns one type or raises.
"""


def parse_port(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None
