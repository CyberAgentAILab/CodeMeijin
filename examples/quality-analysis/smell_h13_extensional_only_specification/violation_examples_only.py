"""SMELL-H13 violation: three examples stand in for a general rule.

`reversed_items` accepts any list, but its test checks three of them,
and infinitely many wrong functions return the right answer on those
three. See `compliant_examples_only.py` for the law that covers every
list.
"""


def reversed_items(items: list[int]) -> list[int]:
    return items[::-1]


def test_reversed_items() -> None:
    assert reversed_items([1, 2, 3]) == [3, 2, 1]
    assert reversed_items([]) == []
    assert reversed_items([7]) == [7]
