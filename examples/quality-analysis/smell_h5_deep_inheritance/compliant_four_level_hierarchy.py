"""SMELL-H5 compliant counterpart: behaviour as functions, one class.

Applies T8 (deep inheritance flattening): each shared behaviour is a
function, and the dog's breed is data rather than a subclass.
"""

from typing import NamedTuple


class Dog(NamedTuple):
    breed: str


def describe_breathing() -> str:
    return "breathes air"


def describe_temperature_control() -> str:
    return "keeps a constant temperature"


def describe_trick(dog: Dog) -> str:
    return f"the {dog.breed} fetches a ball"
