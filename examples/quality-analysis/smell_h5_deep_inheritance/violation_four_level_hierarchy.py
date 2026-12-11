"""SMELL-H5 violation: a class hierarchy three inheritance steps deep.

`Labrador` inherits from `Dog`, which inherits from `Mammal`, which
inherits from `Animal`, so a reader traces four classes to learn what
one object does. See `compliant_four_level_hierarchy.py` for the
composed form (T8).
"""


class Animal:
    def breathe(self) -> str:
        return "breathes air"


class Mammal(Animal):
    def regulate_temperature(self) -> str:
        return "keeps a constant temperature"


class Dog(Mammal):
    def bark(self) -> str:
        return "barks"


class Labrador(Dog):
    def fetch(self) -> str:
        return "fetches a ball"
