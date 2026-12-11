"""SMELL-H13 compliant counterpart: a law over every list, one anchor.

Reversing twice returns the input for every list Hypothesis draws, and
one example pins the order itself, which the law alone permits the
identity function to satisfy.
"""

from hypothesis import given, strategies


def reversed_items(items: list[int]) -> list[int]:
    return items[::-1]


@given(strategies.lists(strategies.integers()))
def test_reversing_twice_returns_the_input(items: list[int]) -> None:
    assert reversed_items(reversed_items(items)) == items


def test_reversed_items_puts_the_last_item_first() -> None:
    assert reversed_items([1, 2, 3]) == [3, 2, 1]
