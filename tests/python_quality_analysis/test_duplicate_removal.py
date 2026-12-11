"""Specification of deduplicate_by_key: the laws it obeys, then anchors.

Order-preserving deduplication is an algorithmic unit over an unbounded
domain — any sequence of items, under any key function — so its
specification is the laws it obeys rather than a list of cases
(SMELL-H13). Three of the properties below characterize it completely:

1. the survivors carry exactly the keys the input carried (nothing lost,
   nothing invented),
2. no key survives twice,
3. the survivor for a key is the item that presented it first.

Idempotence, the survivor count, and order preservation follow from
those three; they are stated anyway because each is a separate way for a
rewrite to go wrong, and each is cheap to check.

Items are generated as (key, payload) pairs over a deliberately narrow
key range, so collisions between *distinct* items are common — that is
what makes "the first one wins" a real claim rather than a vacuous one.
The anchors at the end are witnesses of the same laws that a reader can
verify by eye, including the two key functions the package itself passes
in.
"""

from pathlib import Path
from typing import NamedTuple

from hypothesis import given
from hypothesis import strategies as st
from python_source_strategies import PROPERTY_SETTINGS

from python_quality_analysis.duplicate_removal import deduplicate_by_key
from python_quality_analysis.filesystem_paths import resolve_path


class KeyedItem(NamedTuple):
    """A generated item whose key is only part of it.

    The payload is what makes two items sharing a key distinguishable,
    so a test can tell *which* of them survived.
    """

    key: int
    payload: str


# Narrow enough that a generated list collides on nearly every draw.
DISTINCT_KEYS = 4

keyed_items = st.lists(
    st.builds(
        KeyedItem,
        key=st.integers(min_value=0, max_value=DISTINCT_KEYS - 1),
        payload=st.text(min_size=1, max_size=2),
    ),
    max_size=20,
)


def key_of(item: KeyedItem) -> int:
    """The key half of a generated item."""
    return item.key


class TestLaws:
    @given(items=keyed_items)
    @PROPERTY_SETTINGS
    def test_survivors_carry_exactly_the_input_keys(
        self, items: list[KeyedItem]
    ) -> None:
        survivors = deduplicate_by_key(items, key_of)
        assert {key_of(item) for item in survivors} == {
            key_of(item) for item in items
        }

    @given(items=keyed_items)
    @PROPERTY_SETTINGS
    def test_no_key_survives_twice(self, items: list[KeyedItem]) -> None:
        survivors = deduplicate_by_key(items, key_of)
        assert len({key_of(item) for item in survivors}) == len(survivors)

    @given(items=keyed_items)
    @PROPERTY_SETTINGS
    def test_the_survivor_for_a_key_is_the_earliest_item_holding_it(
        self, items: list[KeyedItem]
    ) -> None:
        survivors = deduplicate_by_key(items, key_of)
        for survivor in survivors:
            earliest = min(
                index
                for index, item in enumerate(items)
                if key_of(item) == key_of(survivor)
            )
            assert items[earliest] == survivor

    @given(items=keyed_items)
    @PROPERTY_SETTINGS
    def test_survivors_keep_the_order_the_input_presented_them_in(
        self, items: list[KeyedItem]
    ) -> None:
        survivors = deduplicate_by_key(items, key_of)
        positions = [items.index(survivor) for survivor in survivors]
        assert positions == sorted(positions)

    @given(items=keyed_items)
    @PROPERTY_SETTINGS
    def test_deduplicating_twice_changes_nothing(
        self, items: list[KeyedItem]
    ) -> None:
        once = deduplicate_by_key(items, key_of)
        assert deduplicate_by_key(once, key_of) == once

    @given(items=keyed_items)
    @PROPERTY_SETTINGS
    def test_one_survivor_per_distinct_key(
        self, items: list[KeyedItem]
    ) -> None:
        survivors = deduplicate_by_key(items, key_of)
        assert len(survivors) == len({key_of(item) for item in items})


class TestAnchors:
    def test_an_empty_sequence_deduplicates_to_nothing(self) -> None:
        assert deduplicate_by_key([], key_of) == []

    def test_a_sequence_without_collisions_passes_through_unchanged(
        self,
    ) -> None:
        items = [KeyedItem(0, "first"), KeyedItem(1, "second")]
        assert deduplicate_by_key(items, key_of) == items

    def test_a_later_collision_loses_to_the_earlier_item(self) -> None:
        kept = KeyedItem(0, "kept")
        dropped = KeyedItem(0, "dropped")
        assert deduplicate_by_key([kept, dropped], key_of) == [kept]

    def test_one_file_under_two_spellings_survives_once(self) -> None:
        spellings = ["package/module.py", "./package/module.py"]
        assert deduplicate_by_key(spellings, resolve_path) == [
            "package/module.py"
        ]

    def test_two_different_files_both_survive(self) -> None:
        paths = ["package/module.py", "package/other.py"]
        assert deduplicate_by_key(paths, resolve_path) == paths

    def test_a_directory_and_the_file_inside_it_are_different_paths(
        self, tmp_path: Path
    ) -> None:
        directory = str(tmp_path)
        inside = str(tmp_path / "module.py")
        assert deduplicate_by_key([directory, inside], resolve_path) == [
            directory,
            inside,
        ]
