"""Tests for violation_detection.py.

find_violations combines the call-graph detectors, each reading one
field of FunctionInfo or the adjacency. Tests build FunctionInfo and
adjacency structures directly (no file I/O).
"""

from dataclasses import replace

from python_quality_analysis.conditional_guard_analysis import (
    GuardExpressionOccurrence,
)
from python_quality_analysis.function_analysis import FunctionInfo
from python_quality_analysis.rule_thresholds import RuleThresholds
from python_quality_analysis.violation_detection import find_violations


def limits(nesting_limit: int) -> RuleThresholds:
    """The guideline's own limits, with the nesting limit a test
    varies."""
    return RuleThresholds(
        statement_limit=10,
        chain_limit=3,
        parameter_limit=5,
        nesting_limit=nesting_limit,
    )


def _info(
    key: str,
    *,
    delegator: bool = False,
    nesting: int = 0,
    parameters: int = 0,
) -> FunctionInfo:
    """Build a FunctionInfo with only the fields violation detection
    reads."""
    return FunctionInfo(
        name=key,
        qualified_name=key,
        file_path="m.py",
        lineno=1,
        nesting_depth=nesting,
        is_pure_delegator=delegator,
        calls=(),
        parameter_count=parameters,
    )


def _guarded_info(
    key: str, *occurrences: GuardExpressionOccurrence
) -> FunctionInfo:
    """Build a FunctionInfo carrying SMELL-H10 guard expression
    occurrences."""
    return replace(_info(key), guard_expression_occurrences=tuple(occurrences))


class TestNestingViolations:
    def test_below_threshold_no_violation(self) -> None:
        functions = {"a": _info("a", nesting=2)}
        assert find_violations(functions, {}, limits(nesting_limit=3)) == []

    def test_at_threshold_is_flagged(self) -> None:
        functions = {"a": _info("a", nesting=3)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert len(violations) == 1
        assert violations[0].smell_id == "SMELL-H2"

    def test_above_threshold_is_flagged(self) -> None:
        functions = {"a": _info("a", nesting=5)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert len(violations) == 1
        assert "nesting depth 5" in violations[0].details

    def test_threshold_parameter_is_respected(self) -> None:
        functions = {"a": _info("a", nesting=2)}
        # Flagged at a limit of 2, not at a limit of 3.
        assert find_violations(functions, {}, limits(nesting_limit=2))
        assert find_violations(functions, {}, limits(nesting_limit=3)) == []


class TestParameterCountViolations:
    def test_five_parameters_no_violation(self) -> None:
        functions = {"a": _info("a", parameters=5)}
        assert find_violations(functions, {}, limits(nesting_limit=3)) == []

    def test_six_parameters_is_high(self) -> None:
        functions = {"a": _info("a", parameters=6)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert len(violations) == 1
        assert violations[0].smell_id == "SMELL-H1"

    def test_details_carry_count_and_threshold(self) -> None:
        functions = {"a": _info("a", parameters=8)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert violations[0].details == "8 parameters (threshold: 5)"


class TestGuardExpressionViolations:
    def test_no_occurrences_no_violation(self) -> None:
        functions = {"a": _guarded_info("a")}
        assert find_violations(functions, {}, limits(nesting_limit=3)) == []

    def test_occurrence_is_high(self) -> None:
        occurrence = GuardExpressionOccurrence(5, "validation fallback")
        functions = {"a": _guarded_info("a", occurrence)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert len(violations) == 1
        assert violations[0].smell_id == "SMELL-H10"

    def test_details_and_line_come_from_the_occurrence(self) -> None:
        occurrence = GuardExpressionOccurrence(5, "validation fallback")
        functions = {"a": _guarded_info("a", occurrence)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert violations[0].details == "validation fallback"
        assert violations[0].line == 5
        assert "m.py:5" in violations[0].location

    def test_each_occurrence_reported_separately(self) -> None:
        first = GuardExpressionOccurrence(5, "validation fallback")
        second = GuardExpressionOccurrence(9, "stacked ternary")
        functions = {"a": _guarded_info("a", first, second)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert [violation.line for violation in violations] == [5, 9]

    def test_location_uses_qualified_name_not_the_dict_key(self) -> None:
        # Aligned with the other detectors: location shows the bare
        # qualified_name, not short_name(key). The dict key carries a
        # module path to prove it is no longer read; the file is already
        # disambiguated in the parens.
        occurrence = GuardExpressionOccurrence(5, "validation fallback")
        functions = {"pkg/m.py::a": _guarded_info("a", occurrence)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        assert violations[0].location == "a  (m.py:5)"
        assert "pkg/m." not in violations[0].location


class TestCombinedViolations:
    def test_no_violations(self) -> None:
        functions = {"a": _info("a", nesting=1), "b": _info("b", nesting=0)}
        adjacency = {"a": ["b"]}
        assert find_violations(functions, adjacency, limits(3)) == []

    def test_reports_all_four_detectors(self) -> None:
        functions = {
            "wide": _info("wide", parameters=6),
            "deep": _info("deep", nesting=4),
            "guarded": _guarded_info(
                "guarded", GuardExpressionOccurrence(5, "x")
            ),
            "a": _info("a"),
            "b": _info("b", delegator=True),
            "c": _info("c"),
        }
        adjacency = {"a": ["b"], "b": ["c"]}
        violations = find_violations(functions, adjacency, limits(3))
        smell_ids = {violation.smell_id for violation in violations}
        assert smell_ids == {
            "SMELL-H1",
            "SMELL-H2",
            "SMELL-H10",
            "SMELL-C4",
        }

    def test_one_function_can_carry_several_smells(self) -> None:
        functions = {"messy": _info("messy", nesting=4, parameters=7)}
        violations = find_violations(functions, {}, limits(nesting_limit=3))
        smell_ids = [violation.smell_id for violation in violations]
        assert smell_ids == ["SMELL-H1", "SMELL-H2"]

    def test_nesting_reported_before_delegation(self) -> None:
        functions = {
            "deep": _info("deep", nesting=4),
            "a": _info("a"),
            "b": _info("b", delegator=True),
            "c": _info("c"),
        }
        adjacency = {"a": ["b"], "b": ["c"]}
        violations = find_violations(functions, adjacency, limits(3))
        assert violations[0].smell_id == "SMELL-H2"
        assert violations[-1].smell_id == "SMELL-C4"
