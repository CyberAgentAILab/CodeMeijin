"""SMELL-M2 compliant counterpart: a parser returns one type or raises.

Invalid input stops at the boundary as an error, so every caller gets
an `int`.
"""


def parse_port(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"port is not an integer: {value!r}")
    return value
