"""SMELL-C3 violation: member reassigned outside ``__init__``.

``TemperatureLog.load`` stores its result in ``self.readings`` and
``TemperatureLog.average`` reads it, so ``average`` only works after
``load`` ran — a hidden call-order contract carried by mutable member
state. See ``compliant_member_reassignment.py``.
"""


class TemperatureLog:
    def __init__(self) -> None:
        self.readings: list[float] = []

    def load(self, raw_line: str) -> None:
        self.readings = [float(field) for field in raw_line.split(",")]

    def average(self) -> float:
        return sum(self.readings) / len(self.readings)
