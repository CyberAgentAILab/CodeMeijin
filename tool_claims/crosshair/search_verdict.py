"""Read claim verdicts from CrossHair's analysis records."""

from collections import Counter
from collections.abc import Sequence
from enum import Enum
from typing import NamedTuple

from crosshair.core_and_libs import (
    AnalysisMessage,
    MessageType,
    analyze_function,
    run_checkables,
)
from crosshair.diff_behavior import BehaviorDiff, diff_behavior
from crosshair.fnutil import FunctionInfo, load_by_qualname
from crosshair.options import DEFAULT_OPTIONS, AnalysisKind, AnalysisOptionSet

# Match the per-path limit of CrossHair's diffbehavior command.
_REVISION_PATH_TIMEOUT_SECONDS = 30.0


class Verdict(Enum):
    CONFIRMED = "confirmed"
    NOT_CONFIRMED = "not confirmed"
    REFUTED = "refuted"
    NOT_ANALYZED = "not analyzed"
    DIFFERENCE_FOUND = "difference found"
    SAME_OVER_ALL_PATHS = "same over all paths"
    NO_DIFFERENCE_FOUND = "no difference found"


class SearchResult(NamedTuple):
    """Pair a typed verdict with diagnostics for a failed assertion.

    Example:
        >>> SearchResult(Verdict.NOT_ANALYZED, "[]").verdict.value
        'not analyzed'
    """

    verdict: Verdict
    evidence: str


_CONTRACT_VERDICTS = {
    MessageType.CONFIRMED: Verdict.CONFIRMED,
    MessageType.CANNOT_CONFIRM: Verdict.NOT_CONFIRMED,
    MessageType.POST_FAIL: Verdict.REFUTED,
    MessageType.EXEC_ERR: Verdict.REFUTED,
    MessageType.POST_ERR: Verdict.REFUTED,
}


def _load_function(target: str) -> FunctionInfo:
    function = load_by_qualname(target)
    if not isinstance(function, FunctionInfo):
        raise ValueError(f"CrossHair target is not a function: {target}")
    if function.get_callable() is None:
        raise ValueError(f"CrossHair could not read the signature: {target}")
    return function


def _contract_verdict(messages: list[AnalysisMessage]) -> Verdict:
    if not messages:
        return Verdict.NOT_ANALYZED
    states = {message.state for message in messages}
    if states.difference(_CONTRACT_VERDICTS):
        raise ValueError(f"CrossHair could not decide the claim: {messages!r}")
    return _CONTRACT_VERDICTS[max(states)]


def check_contract(
    target: str, budget: int, analysis_kinds: Sequence[AnalysisKind]
) -> SearchResult:
    """Check a function's contracts with a fresh analysis budget.

    Example:
        >>> from tool_claims.crosshair.units import path_space
        >>> target = f"{path_space.__name__}.clamp"
        >>> check_contract(target, 5, ()).verdict is Verdict.CONFIRMED
        True
    """
    function = _load_function(target)
    options = AnalysisOptionSet(
        max_uninteresting_iterations=budget,
        analysis_kind=analysis_kinds or None,
    )
    messages = run_checkables(analyze_function(function, options))
    return SearchResult(_contract_verdict(messages), repr(messages))


def _revision_result(
    differences: list[BehaviorDiff], stats: Counter[str]
) -> SearchResult:
    if differences:
        return SearchResult(Verdict.DIFFERENCE_FOUND, repr(differences))
    if stats["exhaustion"]:
        return SearchResult(Verdict.SAME_OVER_ALL_PATHS, repr(stats))
    return SearchResult(Verdict.NO_DIFFERENCE_FOUND, repr(stats))


def compare_revisions(
    earlier_target: str, later_target: str, budget: int
) -> SearchResult:
    """Compare two functions with a fresh budget and path counter.

    Example:
        >>> from tool_claims.crosshair.units import revisions
        >>> earlier = f"{revisions.__name__}.magnitude_before"
        >>> later = f"{revisions.__name__}.magnitude_rewritten"
        >>> compare_revisions(earlier, later, 50).verdict.value
        'same over all paths'
    """
    earlier_function = _load_function(earlier_target)
    later_function = _load_function(later_target)
    stats: Counter[str] = Counter()
    options = DEFAULT_OPTIONS.overlay(
        per_path_timeout=_REVISION_PATH_TIMEOUT_SECONDS,
        max_uninteresting_iterations=budget,
        stats=stats,
    )
    differences = diff_behavior(earlier_function, later_function, options)
    if isinstance(differences, str):
        raise RuntimeError(differences)
    return _revision_result(differences, stats)
