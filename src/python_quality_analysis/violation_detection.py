"""Detect per-function and call-graph violations."""

from __future__ import annotations

from python_quality_analysis.conditional_guard_analysis import (
    GuardExpressionOccurrence,
)
from python_quality_analysis.delegation_detection import (
    find_delegation_chain_violations,
)
from python_quality_analysis.function_analysis import FunctionInfo
from python_quality_analysis.report_records import Violation
from python_quality_analysis.rule_thresholds import RuleThresholds


def find_violations(
    all_functions: dict[str, FunctionInfo],
    adjacency: dict[str, list[str]],
    thresholds: RuleThresholds,
) -> list[Violation]:
    """Run all violation detectors and return combined results.

    Each detector returns its own findings; this function is the only
    place they are joined, so the report order lives here rather than in
    the order the detectors happen to be called.

    Example:
        >>> from python_quality_analysis.function_analysis import (
        ...     FunctionInfo)
        >>> def fn(key, delegator=False, nesting=0, params=0,
        ...        guards=()):
        ...     return FunctionInfo(
        ...         key, key, "m.py", 1, nesting, delegator, (),
        ...         params, tuple(guards))
        >>> occurrence = GuardExpressionOccurrence(5, "x")
        >>> funcs = {"wide": fn("wide", params=6),
        ...          "deep": fn("deep", nesting=4), "a": fn("a"),
        ...          "guarded": fn("guarded", guards=[occurrence]),
        ...          "b": fn("b", delegator=True), "c": fn("c")}
        >>> thresholds = RuleThresholds(10, 3, 5, 3)
        >>> adjacency = {"a": ["b"], "b": ["c"]}
        >>> violations = find_violations(funcs, adjacency, thresholds)
        >>> [v.smell_id for v in violations]
        ['SMELL-H1', 'SMELL-H2', 'SMELL-H10', 'SMELL-C4']
    """
    return [
        *_find_parameter_count_violations(
            all_functions, thresholds.parameter_limit
        ),
        *_find_nesting_violations(all_functions, thresholds.nesting_limit),
        *_find_guard_expression_violations(all_functions),
        *find_delegation_chain_violations(
            all_functions, adjacency, thresholds.chain_limit
        ),
    ]


def _find_parameter_count_violations(
    all_functions: dict[str, FunctionInfo], parameter_limit: int
) -> list[Violation]:
    """Every SMELL-H1 violation among the given functions."""
    return [
        _parameter_count_violation(info, parameter_limit)
        for info in all_functions.values()
        if info.parameter_count > parameter_limit
    ]


def _parameter_count_violation(
    info: FunctionInfo, parameter_limit: int
) -> Violation:
    return Violation(
        smell_id="SMELL-H1",
        description="Excessive arguments",
        location=f"{info.qualified_name}  ({info.file_path}:{info.lineno})",
        details=(
            f"{info.parameter_count} parameters (threshold: {parameter_limit})"
        ),
        file=info.file_path,
        function=info.qualified_name,
        line=info.lineno,
    )


def _find_guard_expression_violations(
    all_functions: dict[str, FunctionInfo],
) -> list[Violation]:
    """Every SMELL-H10 violation among the given functions."""
    return [
        _guard_expression_violation(info, occurrence)
        for info in all_functions.values()
        for occurrence in info.guard_expression_occurrences
    ]


def _guard_expression_violation(
    info: FunctionInfo, occurrence: GuardExpressionOccurrence
) -> Violation:
    return Violation(
        smell_id="SMELL-H10",
        description="Guard logic as expression",
        location=(
            f"{info.qualified_name}  ({info.file_path}:{occurrence.line})"
        ),
        details=occurrence.details,
        file=info.file_path,
        function=info.qualified_name,
        line=occurrence.line,
    )


def _find_nesting_violations(
    all_functions: dict[str, FunctionInfo], nesting_threshold: int
) -> list[Violation]:
    """Every SMELL-H2 violation among the given functions."""
    return [
        _nesting_violation(info, nesting_threshold)
        for info in all_functions.values()
        if info.nesting_depth >= nesting_threshold
    ]


def _nesting_violation(
    info: FunctionInfo, nesting_threshold: int
) -> Violation:
    return Violation(
        smell_id="SMELL-H2",
        description="Deep nesting",
        location=f"{info.qualified_name}  ({info.file_path}:{info.lineno})",
        details=(
            f"nesting depth {info.nesting_depth}"
            f" (threshold: {nesting_threshold})"
        ),
        file=info.file_path,
        function=info.qualified_name,
        line=info.lineno,
    )
