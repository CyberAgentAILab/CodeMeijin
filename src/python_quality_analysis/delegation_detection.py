"""Detect SMELL-C4 delegation chain violations."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from python_quality_analysis.function_analysis import FunctionInfo
from python_quality_analysis.function_keys import short_name
from python_quality_analysis.report_records import Violation


def find_delegation_chain_violations(
    all_functions: dict[str, FunctionInfo],
    adjacency: dict[str, list[str]],
    chain_limit: int,
) -> list[Violation]:
    """Find chains of consecutive pure delegators (A -> B -> C).

    A chain is reported when a non-delegator entry calls into a pure
    delegator and the traced chain spans at least ``chain_limit``
    functions.

    Example:
        >>> from python_quality_analysis.function_analysis import (
        ...     FunctionInfo)
        >>> def fn(key, delegator=False):
        ...     return FunctionInfo(
        ...         key, key, "m.py", 1, 0, delegator, ())
        >>> funcs = {"a": fn("a"), "b": fn("b", delegator=True),
        ...          "c": fn("c")}
        >>> adjacency = {"a": ["b"], "b": ["c"]}
        >>> violations = find_delegation_chain_violations(
        ...     funcs, adjacency, 3)
        >>> [v.smell_id for v in violations]
        ['SMELL-C4']
    """
    return [
        _build_chain_violation(chain, chain[0], all_functions)
        for chain in _first_seen_chains(
            _delegation_chains(all_functions, adjacency, chain_limit)
        )
    ]


def _delegation_chains(
    all_functions: dict[str, FunctionInfo],
    adjacency: dict[str, list[str]],
    chain_limit: int,
) -> Iterator[list[str]]:
    """Every reportable chain, from each caller that is not itself a
    delegator."""
    for key, info in all_functions.items():
        if info.is_pure_delegator:
            continue
        yield from _chains_from(key, adjacency, all_functions, chain_limit)


def _chains_from(
    start: str,
    adjacency: dict[str, list[str]],
    all_functions: dict[str, FunctionInfo],
    chain_limit: int,
) -> Iterator[list[str]]:
    """Chains of ``chain_limit`` or more functions from a non-delegator
    caller."""
    for callee in adjacency.get(start, []):
        if callee not in all_functions:
            continue
        if not all_functions[callee].is_pure_delegator:
            continue
        chain = _extend_delegation_chain(
            [start, callee], adjacency, all_functions
        )
        if len(chain) >= chain_limit:
            yield chain


def _first_seen_chains(chains: Iterable[list[str]]) -> Iterator[list[str]]:
    """Drop chains already yielded, comparing them by their function
    sequence.

    Two entry points can reach the same chain; the guideline reports it
    once.

    Example:
        >>> list(_first_seen_chains(
        ...     [["a", "b"], ["a", "b"], ["a", "c"]]))
        [['a', 'b'], ['a', 'c']]
    """
    seen_keys: set[str] = set()
    for chain in chains:
        chain_key = " -> ".join(chain)
        if chain_key in seen_keys:
            continue
        seen_keys.add(chain_key)
        yield chain


def _build_chain_violation(
    chain: list[str], start: str, all_functions: dict[str, FunctionInfo]
) -> Violation:
    """Build a Violation for a delegation chain."""
    chain_display = " -> ".join(short_name(key) for key in chain)
    delegators = [
        short_name(key)
        for key in chain[1:]
        if all_functions[key].is_pure_delegator
    ]
    start_info = all_functions[start]
    return Violation(
        smell_id="SMELL-C4",
        description="Delegation chain",
        location=(
            f"{start_info.qualified_name}"
            f"  ({start_info.file_path}:{start_info.lineno})"
        ),
        details=(
            f"{chain_display}\n              "
            f"pure delegators: {', '.join(delegators)}"
        ),
        file=start_info.file_path,
        function=start_info.qualified_name,
        line=start_info.lineno,
    )


def _extend_delegation_chain(
    chain: list[str],
    adjacency: dict[str, list[str]],
    all_functions: dict[str, FunctionInfo],
) -> list[str]:
    """The chain continued through consecutive pure delegators.

    Stops at the first function that does real work, which is included
    as the chain's endpoint, or when no unvisited callee remains.
    """
    extended = list(chain)
    seen: set[str] = set(chain)
    while True:
        next_node = _find_next_in_chain(
            extended[-1], adjacency, all_functions, seen
        )
        if next_node is None:
            return extended
        extended.append(next_node)
        seen.add(next_node)
        if not all_functions[next_node].is_pure_delegator:
            return extended


def _is_unvisited_project_function(
    callee: str, all_functions: dict[str, FunctionInfo], seen: set[str]
) -> bool:
    """Whether a callee is a project function this walk has not yet
    visited.

    Example:
        >>> known = {"parse": None}
        >>> _is_unvisited_project_function("parse", known, set())
        True
        >>> _is_unvisited_project_function("parse", known, {"parse"})
        False
        >>> _is_unvisited_project_function("json.loads", known, set())
        False
    """
    return callee in all_functions and callee not in seen


def _find_next_in_chain(
    current: str,
    adjacency: dict[str, list[str]],
    all_functions: dict[str, FunctionInfo],
    seen: set[str],
) -> str | None:
    """Find the next unseen callee in a delegation chain."""
    for callee in adjacency.get(current, []):
        if _is_unvisited_project_function(callee, all_functions, seen):
            return callee
    return None
