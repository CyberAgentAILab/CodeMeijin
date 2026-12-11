"""Unit tests for json_report record builders and serialization.

Covers field mapping from Violation records and statement_counting
result dicts, and fix_ref lookup. That every fix_ref names a real
transformation page, and the transformation the taxonomy prescribes for
that smell, is verified in test_doc_cross_references.py.

The fix_ref values below are written out rather than looked up in
``FIX_REFERENCE_OF_SMELL``: comparing a record against the table the
builder itself reads would hold whatever that table contains, so a
builder wired to the wrong smell's entry would pass. Each literal is the
page the taxonomy prescribes for the smell under test.
"""

import json

import pytest
from raw_registry_documents import python_checked_rules, smell_entries

from python_quality_analysis.json_report import (
    FIX_REFERENCE_OF_SMELL,
    member_mutation_record,
    normalize_record_paths,
    oversized_function_record,
    render_json_report,
    schema_dict_return_record,
    violation_to_record,
)
from python_quality_analysis.member_mutation_detection import MemberMutation
from python_quality_analysis.report_records import (
    FunctionStatementCount,
    Violation,
    ViolationRecord,
)
from python_quality_analysis.schema_dict_return_analysis import (
    SchemaDictReturn,
)

TRANSFORMATIONS = "docs/transformations"


def _make_violation(smell_id: str = "SMELL-H2") -> Violation:
    """Build a Violation with structured fields populated."""
    return Violation(
        smell_id=smell_id,
        description="Deep nesting",
        location="m.deep  (m.py:3)",
        details="nesting depth 4 (threshold: 3)",
        file="m.py",
        function="deep",
        line=3,
    )


def _record_with_file(file: str) -> ViolationRecord:
    """Build a full ViolationRecord carrying the given (absolute) file
    path."""
    return violation_to_record(
        Violation(
            smell_id="SMELL-H2",
            description="Deep nesting",
            location="deep  (m.py:3)",
            details="nesting depth 4 (threshold: 3)",
            file=file,
            function="deep",
            line=3,
        )
    )


class TestViolationToRecord:
    def test_severity_follows_the_smell(self) -> None:
        # The registry file states each severity in a field of its own,
        # while the builder reads the letter of the ID, so the field is
        # an oracle the builder does not consult.
        for smell_id in python_checked_rules():
            record = violation_to_record(_make_violation(smell_id))
            assert record["severity"] == smell_entries()[smell_id]["severity"]

    def test_maps_structured_fields(self) -> None:
        record = violation_to_record(_make_violation())
        assert record["smell_id"] == "SMELL-H2"
        assert record["severity"] == "HIGH"
        assert record["file"] == "m.py"
        assert record["function"] == "deep"
        assert record["line"] == 3
        assert record["detail"] == "nesting depth 4 (threshold: 3)"

    def test_known_smell_gets_fix_ref(self) -> None:
        record = violation_to_record(_make_violation("SMELL-C4"))
        assert record["fix_ref"] == f"{TRANSFORMATIONS}/T4.md"

    def test_unchecked_smell_is_refused_not_given_no_fix(self) -> None:
        with pytest.raises(KeyError, match="SMELL-M4"):
            violation_to_record(_make_violation("SMELL-M4"))


class TestOversizedFunctionRecord:
    def test_builds_critical_c1_record(self) -> None:
        result: FunctionStatementCount = {
            "name": "big",
            "line": 7,
            "statements": 20,
            "exceeds": True,
        }
        record = oversized_function_record("pkg/m.py", result, 10)
        assert record["smell_id"] == "SMELL-C1"
        assert record["severity"] == "CRITICAL"
        assert record["file"] == "pkg/m.py"
        assert record["function"] == "big"
        assert record["line"] == 7
        assert record["detail"] == "20 statements (threshold: 10)"
        assert record["fix_ref"] == f"{TRANSFORMATIONS}/T1.md"


class TestMemberMutationRecord:
    def test_builds_critical_c3_record(self) -> None:
        mutation = MemberMutation(
            "ApiClient", "configure", "settings", "item assignment", 9
        )
        record = member_mutation_record("pkg/m.py", mutation)
        assert record["smell_id"] == "SMELL-C3"
        assert record["severity"] == "CRITICAL"
        assert record["file"] == "pkg/m.py"
        assert record["function"] == "ApiClient.configure"
        assert record["line"] == 9
        expected_detail = (
            "member 'settings' mutated after construction (item assignment)"
        )
        assert record["detail"] == expected_detail
        assert record["fix_ref"] == f"{TRANSFORMATIONS}/T5.md"


class TestSchemaDictReturnRecord:
    def test_builds_high_h11_record(self) -> None:
        signal = "return annotation 'dict' admits heterogeneous values"
        finding = SchemaDictReturn("ApiClient.snapshot", 12, signal)
        record = schema_dict_return_record("pkg/m.py", finding)
        assert record["smell_id"] == "SMELL-H11"
        assert record["severity"] == "HIGH"
        assert record["file"] == "pkg/m.py"
        assert record["function"] == "ApiClient.snapshot"
        assert record["line"] == 12
        assert record["detail"] == signal
        assert record["fix_ref"] == (f"{TRANSFORMATIONS}/T17.md")


class TestNormalizeRecordPaths:
    def test_rewrites_file_relative_to_project_root(self) -> None:
        records = normalize_record_paths(
            [_record_with_file("/proj/pkg/m.py")], "/proj"
        )
        assert records[0]["file"] == "pkg/m.py"

    def test_preserves_other_fields(self) -> None:
        records = normalize_record_paths(
            [_record_with_file("/proj/m.py")], "/proj"
        )
        assert records[0]["file"] == "m.py"
        assert records[0]["smell_id"] == "SMELL-H2"
        assert records[0]["line"] == 3

    def test_empty_records_return_empty(self) -> None:
        assert normalize_record_paths([], "/proj") == []


class TestRenderJsonReport:
    def test_round_trips_through_json(self) -> None:
        records = [violation_to_record(_make_violation())]
        parsed = json.loads(render_json_report(records))
        assert parsed == {"violations": records}

    def test_empty_report(self) -> None:
        assert json.loads(render_json_report([])) == {"violations": []}


class TestFixReferences:
    def test_every_rule_the_checker_reports_has_one(self) -> None:
        checked = set(python_checked_rules())
        assert checked - set(FIX_REFERENCE_OF_SMELL) == set()
