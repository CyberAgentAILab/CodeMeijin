"""SMELL-M2 compliant counterpart: the family of variants has a name.

`Shape` names the family, so `area` inspects which variant of one
concept it received. Its caller holds only a `Shape`, so it could not
choose a per-variant function without the same inspection.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Circle:
    radius: float


@dataclass(frozen=True)
class Square:
    side: float


type Shape = Circle | Square


def area(shape: Shape) -> float:
    match shape:
        case Circle(radius=radius):
            return math.pi * radius**2
        case Square(side=side):
            return side**2
