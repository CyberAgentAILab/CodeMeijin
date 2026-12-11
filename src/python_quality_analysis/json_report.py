"""Convert violations into machine-readable JSON records.

Each record carries the smell ID, location, and a ``fix_ref`` pointing
at the page of the transformation that fixes that smell, so
automated consumers (e.g. Claude Code hooks) can jump straight to the
relevant guidance.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

from python_quality_analysis.filesystem_paths import (
    is_excluded_path,
    relative_path,
)
from python_quality_analysis.language_derivation import LanguageFile
from python_quality_analysis.member_mutation_detection import MemberMutation
from python_quality_analysis.registry_files import (
    shipped_general_layer,
    shipped_python_language_file,
)
from python_quality_analysis.report_records import (
    FunctionStatementCount,
    Violation,
    ViolationRecord,
)
from python_quality_analysis.rule_registry import (
    GeneralLayer,
    Severity,
    SmellId,
    severity_of,
)
from python_quality_analysis.schema_dict_return_analysis import (
    SchemaDictReturn,
)
from python_quality_analysis.transformation_pages import fix_references_of
from python_quality_analysis.type_dispatch_analysis import TypeDispatch

# Consumers such as the quality-fix skill read the records under this
# key, so the generated skill names it from here.
VIOLATIONS_KEY = "violations"


def checked_fix_references(
    general: GeneralLayer, language: LanguageFile
) -> dict[SmellId, str]:
    """Return the fix reference of each rule the language file checks.

    Only a checked rule gets one, so a record for a smell no detector
    should emit fails loudly rather than carrying a plausible fix.

    Example:
        >>> general = shipped_general_layer()
        >>> language = shipped_python_language_file(general)
        >>> references = checked_fix_references(general, language)
        >>> set(references) == set(language.checked_rules)
        True
    """
    references = fix_references_of(general)
    return {
        smell_id: references[smell_id]
        for smell_id in sorted(language.checked_rules)
    }


# Read once at import, as the thresholds are: a corrupt shipped
# registry should stop the program before any file is analyzed.
_GENERAL_LAYER = shipped_general_layer()
FIX_REFERENCE_OF_SMELL = checked_fix_references(
    _GENERAL_LAYER, shipped_python_language_file(_GENERAL_LAYER)
)


def severity_of_smell(smell_id: str) -> Severity:
    """Return the severity of the smell an ID names.

    Every report reads a severity through this one function. A detector
    names the rule a finding breaks and nothing more: the severity
    labels a finding already decided, so it is a fact about the rule,
    and the registry states it in the letter of the ID.

    Example:
        >>> severity_of_smell("SMELL-C3")
        'CRITICAL'
    """
    return severity_of(SmellId(smell_id))


def violation_to_record(violation: Violation) -> ViolationRecord:
    """Convert a call-graph Violation into the canonical JSON record.

    The ``fix_ref`` is derived from the registry. A smell ID with no
    entry in ``FIX_REFERENCE_OF_SMELL`` raises ``KeyError`` rather than
    producing a record with no fix: an ID the checker may emit is one
    ``rules/python.json`` lists in ``checked_rules``, and the registry
    rejects a checked rule that names no transformation.

    Example:
        >>> v = Violation("SMELL-H2", "Deep nesting", "m.f  (m.py:3)",
        ...               "nesting depth 4 (threshold: 3)",
        ...               "m.py", "f", 3)
        >>> violation_to_record(v)["severity"]
        'HIGH'
        >>> violation_to_record(v)["fix_ref"]
        'docs/transformations/T3.md'
    """
    return {
        "smell_id": violation.smell_id,
        "severity": severity_of_smell(violation.smell_id),
        "file": violation.file,
        "function": violation.function,
        "line": violation.line,
        "detail": violation.details,
        "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId(violation.smell_id)],
    }


def oversized_function_record(
    file_path: str, function_result: FunctionStatementCount, threshold: int
) -> ViolationRecord:
    """Build a SMELL-C1 JSON record from a statement_counting result
    dict.

    Example:
        >>> result = {
        ...     "name": "big", "line": 1,
        ...     "statements": 20, "exceeds": True}
        >>> record = oversized_function_record("m.py", result, 10)
        >>> record["detail"]
        '20 statements (threshold: 10)'
    """
    return {
        "smell_id": "SMELL-C1",
        "severity": severity_of_smell("SMELL-C1"),
        "file": file_path,
        "function": function_result["name"],
        "line": function_result["line"],
        "detail": f"{function_result['statements']} statements"
        f" (threshold: {threshold})",
        "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId("SMELL-C1")],
    }


def member_mutation_record(
    file_path: str, mutation: MemberMutation
) -> ViolationRecord:
    """Build a SMELL-C3 JSON record from a detected member mutation.

    Example:
        >>> from python_quality_analysis import (
        ...     member_mutation_detection as detection)
        >>> mutation = detection.MemberMutation(
        ...     "ApiClient", "configure", "settings",
        ...     "item assignment", 7)
        >>> member_mutation_record("m.py", mutation)["detail"]
        "member 'settings' mutated after construction (item assignment)"
    """
    return {
        "smell_id": "SMELL-C3",
        "severity": severity_of_smell("SMELL-C3"),
        "file": file_path,
        "function": f"{mutation.class_name}.{mutation.method_name}",
        "line": mutation.line,
        "detail": f"member '{mutation.member_name}' mutated after construction"
        f" ({mutation.mutation_kind})",
        "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId("SMELL-C3")],
    }


def schema_dict_return_record(
    file_path: str, finding: SchemaDictReturn
) -> ViolationRecord:
    """Build a SMELL-H11 JSON record from a schema-dict-return finding.

    Example:
        >>> from python_quality_analysis import (
        ...     schema_dict_return_analysis as analysis)
        >>> finding = analysis.SchemaDictReturn(
        ...     "build", 4,
        ...     "return annotation 'dict' admits heterogeneous values")
        >>> schema_dict_return_record("m.py", finding)["smell_id"]
        'SMELL-H11'
    """
    return {
        "smell_id": "SMELL-H11",
        "severity": severity_of_smell("SMELL-H11"),
        "file": file_path,
        "function": finding.function_name,
        "line": finding.line,
        "detail": finding.signal,
        "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId("SMELL-H11")],
    }


def type_dispatch_record(
    file_path: str, finding: TypeDispatch
) -> ViolationRecord:
    """Build a SMELL-M2 JSON record from a type-dispatch finding.

    Example:
        >>> finding = TypeDispatch(
        ...     "mean", 3, "parameter 'values' has no annotation")
        >>> type_dispatch_record("m.py", finding)["fix_ref"]
        'docs/transformations/T9.md'
    """
    return {
        "smell_id": "SMELL-M2",
        "severity": severity_of_smell("SMELL-M2"),
        "file": file_path,
        "function": finding.function_name,
        "line": finding.line,
        "detail": finding.signal,
        "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId("SMELL-M2")],
    }


def render_json_report(records: Sequence[ViolationRecord]) -> str:
    """Serialize violation records as a stable, indented JSON document.

    Example:
        >>> render_json_report([])
        '{\\n  "violations": []\\n}'
    """
    return json.dumps({VIOLATIONS_KEY: records}, indent=2)


def normalize_record_paths(
    records: list[ViolationRecord], project_root: str
) -> list[ViolationRecord]:
    """Rewrite each record's file path relative to the project root.

    Example:
        >>> record = {
        ...     "smell_id": "SMELL-C1",
        ...     "severity": "CRITICAL",
        ...     "file": "/proj/pkg/m.py",
        ...     "function": "summarize_items",
        ...     "line": 10,
        ...     "detail": "18 statements",
        ...     "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId("SMELL-C1")],
        ... }
        >>> normalize_record_paths([record], "/proj")[0]["file"]
        'pkg/m.py'
    """
    return [
        {**record, "file": relative_path(record["file"], project_root)}
        for record in records
    ]


def drop_excluded_records(
    records: list[ViolationRecord], exclude_patterns: list[str]
) -> list[ViolationRecord]:
    """Every record whose file is not covered by an exclude pattern.

    Selecting the input files is not enough on its own: a call graph
    reaches beyond the files handed to it, so an excluded file can still
    be traversed as a dependency of an included one and reported from
    there. Judging every record by the same patterns is what makes
    ``--exclude`` mean "report nothing from here". Paths are already
    relative to the project root by the time a record is filtered, so
    the patterns match what the report prints.

    Example:
        >>> record = {
        ...     "smell_id": "SMELL-C1",
        ...     "severity": "CRITICAL",
        ...     "file": "examples/quality-analysis/violation_c1.py",
        ...     "function": "summarize_items",
        ...     "line": 10,
        ...     "detail": "18 statements",
        ...     "fix_ref": FIX_REFERENCE_OF_SMELL[SmellId("SMELL-C1")],
        ... }
        >>> drop_excluded_records([record], ["examples/**"])
        []
        >>> len(drop_excluded_records([record], ["spec/**"]))
        1
    """
    return [
        record
        for record in records
        if not is_excluded_path(record["file"], exclude_patterns)
    ]
