"""Order-preserving duplicate removal, shared by the CLIs and the
reporters."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable


def deduplicate_by_key[ItemType, KeyType: Hashable](
    items: Iterable[ItemType], key_of_item: Callable[[ItemType], KeyType]
) -> list[ItemType]:
    """The given items with every later duplicate dropped, first
    occurrence kept.

    Two items are the same when ``key_of_item`` maps them to the same
    key, so the caller states what "the same" means — where a path
    points, or which finding a violation record reports. What the
    function guarantees does not depend on that choice: the survivors
    carry exactly the keys the input carried, no key twice, each
    represented by the first item that presented it.

    Examples:
        >>> deduplicate_by_key(["b", "a", "b"], str)
        ['b', 'a']
        >>> deduplicate_by_key([1, -1, 2], abs)
        [1, 2]
    """
    seen_keys: set[KeyType] = set()
    unique_items: list[ItemType] = []
    for item in items:
        key = key_of_item(item)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        unique_items.append(item)
    return unique_items
