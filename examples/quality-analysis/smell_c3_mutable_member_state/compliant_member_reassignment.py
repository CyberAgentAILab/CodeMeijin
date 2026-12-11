"""SMELL-C3 compliant counterpart: data returned and passed explicitly.

Applies T5 (member variable elimination): parsing returns the readings
and the orchestrator passes them onward, so no function depends on
another having run first and the class dissolves into standalone
functions.
"""


def parse_readings(raw_line: str) -> list[float]:
    return [float(field) for field in raw_line.split(",")]


def average_reading(readings: list[float]) -> float:
    return sum(readings) / len(readings)


def average_from_raw_line(raw_line: str) -> float:
    readings = parse_readings(raw_line)
    return average_reading(readings)
