"""SMELL-M2 violation: the variants are listed in the annotation.

`area` matches on which shape it received, but the annotation writes
the union out in place, so the family has no name a reader can look
up. See `compliant_unnamed_variant_union.py`, which names it.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Circle:
    radius: float


@dataclass(frozen=True)
class Square:
    side: float


def area(shape: Circle | Square) -> float:
    match shape:
        case Circle(radius=radius):
            return math.pi * radius**2
        case Square(side=side):
            return side**2
