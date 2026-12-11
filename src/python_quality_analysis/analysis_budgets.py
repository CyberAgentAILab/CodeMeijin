"""How much work the analyzers do, read from configuration not from
code.

A budget is not a rule. No smell declares it, so it has no place in the
rule registry under ``rules/``. It still changes the report: a
``SMELL-C4`` chain that starts below ``max_depth`` call steps is never
reached, so it is never reported. That makes a budget a tunable
parameter, and a tunable parameter lives in a reviewable file rather
than in the code.

``analysis_budgets.json`` beside this module holds the shipped budgets
and ships inside the wheel, so an installed checker needs no
configuration of its own. A project that wants different budgets passes
``--budgets`` to a CLI, and the file it names replaces the shipped one.

Every rejection here is deliberate. A configuration file that quietly
loses a budget is worse than no file at all, because the run still
produces a report — one nobody can reproduce.
"""

from __future__ import annotations

import json
from importlib import resources
from typing import NamedTuple

from python_quality_analysis.argument_rejection import (
    RejectedArgument,
    exit_on_a_rejected_argument,
)

SHIPPED_FILE_NAME = "analysis_budgets.json"

# A rejected configuration is JSON the user wrote, so the message names
# what they typed rather than the Python type it parsed to: someone who
# wrote `null` should not have to know that Python calls it NoneType.
JSON_TYPE_NAMES = {
    type(None): "null",
    bool: "a boolean",
    int: "a number",
    float: "a number",
    str: "a string",
    list: "an array",
}


class AnalysisBudgets(NamedTuple):
    """The limits on how much of a project one run of the analyzers
    reads."""

    max_depth: int


def budgets_from_mapping(
    values: dict[str, object], source: str
) -> AnalysisBudgets:
    """Build the budgets from a parsed configuration, or raise.

    ``source`` names the file in any error, so a rejected configuration
    says which one it was.

    Example:
        >>> budgets_from_mapping({"max_depth": 4}, "a.json").max_depth
        4
        >>> budgets_from_mapping({}, "a.json")
        Traceback (most recent call last):
        ValueError: a.json: missing budgets: max_depth
    """
    expected = set(AnalysisBudgets._fields)
    _reject_unexpected_keys(set(values) - expected, source)
    _reject_missing_keys(expected - set(values), source)
    return AnalysisBudgets(
        *(
            _positive_integer(values[name], name, source)
            for name in AnalysisBudgets._fields
        )
    )


def _reject_unexpected_keys(unexpected: set[str], source: str) -> None:
    """Raise when a configuration names a budget that does not exist."""
    if not unexpected:
        return
    named = ", ".join(sorted(unexpected))
    raise ValueError(f"{source}: unknown budgets: {named}")


def _reject_missing_keys(missing: set[str], source: str) -> None:
    """Raise when a configuration leaves a budget unset.

    Unset is not the same as "use the shipped value": a file that is
    meant to be the whole configuration has to state all of it, or
    reading it tells you less than it appears to.
    """
    if not missing:
        return
    named = ", ".join(sorted(missing))
    raise ValueError(f"{source}: missing budgets: {named}")


def _positive_integer(value: object, name: str, source: str) -> int:
    """Return value as a budget, or raise if it cannot be one.

    ``bool`` is excluded on purpose: ``True`` is an ``int`` in Python,
    and a budget of ``True`` would silently mean 1.

    Example:
        >>> _positive_integer(10, "max_depth", "a.json")
        10
        >>> _positive_integer(0, "max_depth", "a.json")
        Traceback (most recent call last):
        ValueError: a.json: max_depth must be a positive integer, got 0
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(
            f"{source}: {name} must be a positive integer, got {value!r}"
        )
    return value


def budgets_from_json_text(text: str, source: str) -> AnalysisBudgets:
    """Build the budgets from JSON text, or raise naming the source.

    Public because it is the pure part of loading: text in, a record or
    a ``ValueError`` out, no file system. Everything worth testing about
    a malformed configuration is testable here, without writing a file.

    Both ways text can fail before it is even a mapping are converted
    here: text that is not JSON, and JSON that is not an object.
    ``JSONDecodeError`` already subclasses ``ValueError``, but its
    message names a line and column and never the file, so it is
    re-raised with the source in front. A top-level ``null`` or list is
    worse: it reaches ``set(values)`` as a ``TypeError``, which no
    caller catches.

    Example:
        >>> budgets_from_json_text("[]", "a.json")
        Traceback (most recent call last):
        ValueError: a.json: expected a JSON object, got an array
    """
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as unparseable:
        raise ValueError(f"{source}: invalid JSON: {unparseable}") from None
    if not isinstance(parsed, dict):
        found = JSON_TYPE_NAMES.get(type(parsed), type(parsed).__name__)
        raise ValueError(f"{source}: expected a JSON object, got {found}")
    return budgets_from_mapping(parsed, source)


def shipped_budgets() -> AnalysisBudgets:
    """Return the budgets this release runs with when no file is named.

    Read from the packaged file rather than written here, so no budget
    exists as a literal in the code the analyzers are built from.

    Example:
        >>> shipped_budgets().max_depth
        6
    """
    package_files = resources.files("python_quality_analysis")
    text = (package_files / SHIPPED_FILE_NAME).read_text(encoding="utf-8")
    return budgets_from_json_text(text, SHIPPED_FILE_NAME)


def budgets_from_file(file_path: str) -> AnalysisBudgets:
    """Return the budgets a project's own configuration file states.

    Every rejection is a ``ValueError`` naming ``file_path``, so
    ``budgets_from_argument`` can turn any of them into one line on
    stderr and status 2.
    """
    with open(file_path, encoding="utf-8") as file_handle:
        text = file_handle.read()
    return budgets_from_json_text(text, file_path)


def budgets_from_argument(budgets_path: str | None) -> AnalysisBudgets:
    """Return the budgets a ``--budgets`` path names, or exit status 2.

    With no path the shipped file is the source. A named file replaces
    it whole, so exactly one file states every budget of a run.

    Example:
        >>> budgets_from_argument(None) == SHIPPED_BUDGETS
        True
    """
    try:
        return _configured_budgets(budgets_path)
    except RejectedArgument as rejection:
        exit_on_a_rejected_argument(rejection)


def _configured_budgets(budgets_path: str | None) -> AnalysisBudgets:
    if budgets_path is None:
        return SHIPPED_BUDGETS
    try:
        return budgets_from_file(budgets_path)
    except (OSError, ValueError) as rejection:
        raise RejectedArgument(str(rejection)) from rejection


def max_depth_from_arguments(
    budgets_path: str | None, max_depth_flag: int | None
) -> int:
    """Return the run's ``max_depth``, or exit status 2 on a second
    source.

    A budgets file always states ``max_depth``, so ``--max-depth`` could
    only ever be a second source for it. Two sources are rejected rather
    than ranked: a precedence rule would give two people running the
    same command different numbers, with nothing in the report saying
    which one was used.

    Example:
        >>> shipped_depth = SHIPPED_BUDGETS.max_depth
        >>> max_depth_from_arguments(None, None) == shipped_depth
        True
    """
    try:
        return configured_max_depth(budgets_path, max_depth_flag)
    except RejectedArgument as rejection:
        exit_on_a_rejected_argument(rejection)


def configured_max_depth(
    budgets_path: str | None, max_depth_flag: int | None
) -> int:
    """Read the search depth or raise `RejectedArgument`.

    Example:
        >>> shipped_depth = SHIPPED_BUDGETS.max_depth
        >>> configured_max_depth(None, None) == shipped_depth
        True
    """
    if max_depth_flag is not None:
        source = budgets_path or SHIPPED_FILE_NAME
        raise RejectedArgument(
            f"--max-depth: {source} already states max_depth;"
            " pass a budgets file with --budgets to change it"
        )
    return _configured_budgets(budgets_path).max_depth


# Read once at import: a corrupt shipped file should stop the program
# here, not at whichever analyzer happens to want a number first.
SHIPPED_BUDGETS = shipped_budgets()
