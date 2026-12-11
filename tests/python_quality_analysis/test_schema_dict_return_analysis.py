"""Unit tests for the SMELL-H11 schema-dict-return detector.

Covers signal A (weak dict return annotations), signal B (unannotated
functions returning hand-written schema literals), and the trust
boundaries: precise mapping annotations, record annotations, and
homogeneous literals are never reported.
"""

from pathlib import Path
from textwrap import dedent

from python_quality_analysis.schema_dict_return_analysis import (
    SchemaDictReturn,
    find_file_schema_dict_returns,
    find_schema_dict_returns,
)


def _findings(source: str) -> list[SchemaDictReturn]:
    """Run the detector over dedented source text."""
    return find_schema_dict_returns(dedent(source))


class TestWeakAnnotationSignal:
    def test_bare_dict_annotation(self) -> None:
        source = "def build() -> dict:\n    return {}"
        assert [finding.function_name for finding in _findings(source)] == [
            "build"
        ]

    def test_dict_str_object_annotation(self) -> None:
        source = "def build() -> dict[str, object]:\n    return {}"
        finding = _findings(source)[0]
        assert "dict[str, object]" in finding.signal

    def test_dict_str_any_annotation(self) -> None:
        source = "def build() -> dict[str, Any]:\n    return {}"
        assert len(_findings(source)) == 1

    def test_typing_dict_spelling(self) -> None:
        source = "def build() -> typing.Dict[str, object]:\n    return {}"
        assert len(_findings(source)) == 1

    def test_homogeneous_mapping_annotation_passes(self) -> None:
        source = "def count() -> dict[str, int]:\n    return {}"
        assert _findings(source) == []

    def test_record_annotation_passes(self) -> None:
        source = "def build() -> EndpointSettings:\n    return make()"
        assert _findings(source) == []

    def test_method_reported_with_class_qualification(self) -> None:
        source = """
        class ApiClient:
            def snapshot(self) -> dict[str, object]:
                return {}
        """
        assert [f.function_name for f in _findings(source)] == [
            "ApiClient.snapshot"
        ]


class TestSchemaLiteralSignal:
    def test_heterogeneous_literal_in_unannotated_function(self) -> None:
        source = """
        def report():
            return {"status": "ok", "count": 3}
        """
        assert [finding.line for finding in _findings(source)] == [3]

    def test_homogeneous_literal_passes(self) -> None:
        source = """
        def seed_counters():
            return {"error": 0, "warning": 0}
        """
        assert _findings(source) == []

    def test_single_key_literal_passes(self) -> None:
        source = """
        def wrap():
            return {"payload": 3}
        """
        assert _findings(source) == []

    def test_non_literal_keys_pass(self) -> None:
        source = """
        def index(items):
            return {item: 0 for item in items}
        """
        assert _findings(source) == []

    def test_annotated_function_is_trusted(self) -> None:
        source = """
        def report() -> "JobReport":
            return {"status": "ok", "count": 3}
        """
        assert _findings(source) == []

    def test_nested_function_literal_belongs_to_inner(self) -> None:
        source = """
        def outer():
            def inner():
                return {"status": "ok", "count": 3}
            return inner
        """
        assert [f.function_name for f in _findings(source)] == ["outer.inner"]


class TestReporting:
    def test_findings_sorted_by_line(self) -> None:
        source = """
        def first() -> dict:
            return {}

        def second() -> dict[str, object]:
            return {}
        """
        assert [finding.line for finding in _findings(source)] == [2, 5]

    def test_find_file_reads_from_disk(self, tmp_path: Path) -> None:
        file_path = tmp_path / "sample.py"
        file_path.write_text("def build() -> dict:\n    return {}\n")
        findings = find_file_schema_dict_returns(str(file_path))
        assert [finding.function_name for finding in findings] == ["build"]
