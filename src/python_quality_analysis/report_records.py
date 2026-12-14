"""Typed shapes for the machine-readable records the quality reporters
emit.

These give each key a precise type (so ``record["line"]`` is an ``int``,
not a union) while still being plain dicts at runtime, which keeps JSON
serialization and the existing doctests unchanged.
"""

from __future__ import annotations

from typing import NamedTuple, TypedDict

from python_quality_analysis.language_derivation import RuleLevel

# The whole text report of a run that reports no violation. The Claude
# Code hook compares the report with it, because a run whose violations
# are all at the warn level also exits 0.
NO_VIOLATIONS_REPORT = "No violations found."


class Violation(NamedTuple):
    """A call-graph finding shared by the text and JSON reporters.

    Example:
        >>> finding = Violation(
        ...     "SMELL-H2", "Deep nesting", "nesting depth 3",
        ...     file="app.py", function="load_config", line=12)
        >>> (finding.file, finding.function, finding.line)
        ('app.py', 'load_config', 12)
    """

    smell_id: str
    description: str
    details: str
    file: str = ""
    function: str = ""
    line: int = 0


class FunctionStatementCount(TypedDict):
    """One function's statement count, produced by
    statement_counting."""

    name: str
    line: int
    statements: int
    exceeds: bool


class ViolationRecord(TypedDict):
    """One detected smell, ready for JSON output or a text report
    row."""

    smell_id: str
    severity: str
    file: str
    function: str
    line: int
    detail: str
    fix_ref: str


class LeveledViolationRecord(ViolationRecord):
    """A violation record of ``check-quality``, with the level of the
    rule it breaks."""

    level: RuleLevel
