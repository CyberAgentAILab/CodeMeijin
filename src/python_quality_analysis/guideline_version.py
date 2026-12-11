"""The check that a team's language file matches the running checker.

A rule ID can change meaning between releases, so a language file
states the guideline version it is written for, and a run that reads a
team's file compares that version with the checker's by exact match.
The comparison takes the stated version, not the file, so it is the
same wherever the file came from.

The shipped ``rules/python.json`` is not compared at runtime: it ships
in the same commit as the checker, so a test compares its version with
``pyproject.toml`` instead.
"""

from __future__ import annotations

from python_quality_analysis.language_derivation import GuidelineVersion

# The distribution ``importlib.metadata.version`` reads the checker's
# version from, as ``pyproject.toml`` names it.
CHECKER_DISTRIBUTION = "codemeijin"


def reject_a_guideline_version_mismatch(
    stated: GuidelineVersion | None, source: str, checker_version: str
) -> None:
    """Raise ``ValueError`` when a file states another guideline
    version than the checker's.

    A file that states no version passes.

    Example:
        >>> reject_a_guideline_version_mismatch(
        ...     GuidelineVersion("10.1.0"), "a.json", "10.1.0")
        >>> reject_a_guideline_version_mismatch(
        ...     GuidelineVersion("10.1.0"), "a.json", "10.2.0")
        Traceback (most recent call last):
        ValueError: a.json is written for guideline 10.1.0, and this \
checker is 10.2.0.
               Run the checker at v10.1.0, or update the file to 10.2.0.
    """
    if stated is None:
        return
    if stated == checker_version:
        return
    raise ValueError(
        f"{source} is written for guideline {stated}, and this checker"
        f" is {checker_version}.\n"
        f"       Run the checker at v{stated}, or update the file to"
        f" {checker_version}."
    )
