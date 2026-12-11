#!/usr/bin/env python3
"""Run all quality detectors over one or more Python files.

Single entry point combining every detector: the single-file ones
(statement_counting, member_mutation_detection,
schema_dict_return_analysis and type_dispatch_analysis) and the
call-graph ones. The rules they check are the ``checked_rules`` of
``rules/python.json``.

Intended for automated consumers such as a Claude Code PostToolUse hook,
which need one command per edited file and machine-readable output
(--format json).

Usage:
    check-quality <path> [path ...] [OPTIONS]

A path is a Python file or a directory to walk for ``*.py`` files.

The thresholds and the level of each rule are the ones
``rules/python.json`` states, or the ones in the language file
``--config`` names, which replaces it. How far
the call graph reaches is ``max_depth`` in ``analysis_budgets.json``, or
in the file ``--budgets`` names. Run with --help for the options.

Exit code 1 if any violation of an ``error`` rule is found, and 2 if an
argument is unusable: an invalid language or budgets file, or a file
that does not parse. A ``warn`` violation is reported and leaves the
exit code 0, and an ``off`` rule is not reported.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Literal

import tyro
from tyro.conf import Positional

from python_quality_analysis.analysis_budgets import configured_max_depth
from python_quality_analysis.argument_rejection import (
    RejectedArgument,
    exit_on_a_rejected_argument,
)
from python_quality_analysis.call_graph_edges import build_adjacency
from python_quality_analysis.duplicate_removal import deduplicate_by_key
from python_quality_analysis.filesystem_paths import (
    at_least_one_path,
    resolve_path,
    selected_python_files,
)
from python_quality_analysis.graph_traversal import (
    CallGraphBuilder,
    ParseCache,
    build_parse_cache,
)
from python_quality_analysis.json_report import (
    drop_excluded_records,
    member_mutation_record,
    normalize_record_paths,
    oversized_function_record,
    render_json_report,
    schema_dict_return_record,
    type_dispatch_record,
    violation_to_record,
)
from python_quality_analysis.language_derivation import RuleLevel
from python_quality_analysis.member_mutation_detection import (
    find_file_member_mutations,
)
from python_quality_analysis.parsable_sources import require_parsable_files
from python_quality_analysis.report_records import (
    NO_VIOLATIONS_REPORT,
    LeveledViolationRecord,
    ViolationRecord,
)
from python_quality_analysis.rule_levels import has_an_error, leveled_records
from python_quality_analysis.rule_registry import SmellId
from python_quality_analysis.rule_thresholds import (
    RuleThresholds,
    configured_rule_settings,
)
from python_quality_analysis.schema_dict_return_analysis import (
    find_file_schema_dict_returns,
)
from python_quality_analysis.statement_counting import analyze_file
from python_quality_analysis.type_dispatch_analysis import (
    find_file_type_dispatches,
)
from python_quality_analysis.violation_detection import find_violations

# Scripts read 1 as "a violation of an error rule found", apart from the
# status 2 a rejected argument exits with.
VIOLATIONS_FOUND_EXIT_CODE = 1
# The text report labels each fix reference, so a reader of the hook's
# feedback finds the transformation page by this label.
FIX_LABEL = "fix:"


@dataclass(frozen=True)
class QualityCheckSettings:
    """Run all quality detectors on Python files; the rules they check
    are the checked_rules of rules/python.json."""

    files: Annotated[
        Positional[list[str]], tyro.conf.arg(constructor=at_least_one_path)
    ]
    """Python files to analyze, or directories to walk for them."""
    exclude: Annotated[tuple[str, ...], tyro.conf.UseAppendAction] = ()
    """Glob for paths to skip, matched whole against the path and the
    directories above it; repeat the flag to skip more than one."""
    format: Literal["text", "json"] = "text"
    """Output format (json emits machine-readable violation records)."""
    project_root: str = "."
    """Project root for imports."""
    max_depth: int | None = None
    """Rejected: the budgets file states max_depth, so this flag would
    be a second source for it. Pass a budgets file with --budgets
    instead."""
    config: str | None = None
    """Language file to read the rule thresholds from, in place of the
    shipped rules/python.json."""
    budgets: str | None = None
    """Budgets file to read max_depth from, in place of the shipped
    analysis_budgets.json. max_depth is how many call steps to follow
    out from each function in the files given. The call-graph detectors
    run over every function the traversal reaches, so raising it reports
    them in imported files too; the rest only ever see the files you
    name."""


def parse_arguments(
    args: list[str], *, program_name: str | None = None
) -> QualityCheckSettings:
    """Parse command-line arguments for the combined quality check.

    The dataclass above *is* the argument list: each field is one flag,
    its docstring is the help text, and its type is what the parser
    enforces. So every reader of the result is type-checked, where an
    ``argparse.Namespace`` would have made a misspelled field an ``Any``
    nobody catches until that line runs.

    No flag states a threshold. A threshold comes from exactly one
    language file, so a run never has to choose between two values for
    it.

    Example:
        >>> parse_arguments(["a.py", "--format", "json"]).format
        'json'
    """
    return tyro.cli(QualityCheckSettings, args=args, prog=program_name)


def collect_oversized_functions(
    file_path: str, statement_threshold: int
) -> list[ViolationRecord]:
    """Collect SMELL-C1 records for functions over the statement
    threshold."""
    results = analyze_file(file_path, statement_threshold)
    return [
        oversized_function_record(file_path, result, statement_threshold)
        for result in results
        if result["exceeds"]
    ]


def collect_member_mutations(file_path: str) -> list[ViolationRecord]:
    """Collect SMELL-C3 records for members mutated after construction.

    Writes inside ``__init__`` and ``__post_init__`` are the
    construction phase and are exempt.
    """
    mutations = find_file_member_mutations(file_path)
    return [
        member_mutation_record(file_path, mutation) for mutation in mutations
    ]


def collect_schema_dict_returns(file_path: str) -> list[ViolationRecord]:
    """Collect SMELL-H11 records for functions returning schema-keyed
    dicts."""
    findings = find_file_schema_dict_returns(file_path)
    return [
        schema_dict_return_record(file_path, finding) for finding in findings
    ]


def collect_type_dispatches(file_path: str) -> list[ViolationRecord]:
    """Collect SMELL-M2 records for functions that dispatch on a
    parameter's type."""
    findings = find_file_type_dispatches(file_path)
    return [type_dispatch_record(file_path, finding) for finding in findings]


def collect_graph_violations(
    file_path: str,
    project_root: str,
    max_depth: int,
    thresholds: RuleThresholds,
    cache: ParseCache,
) -> list[ViolationRecord]:
    """Collect the records of every call-graph detector."""
    builder = CallGraphBuilder(project_root, max_depth, cache=cache)
    all_functions, edges = builder.build(file_path, None)
    adjacency = build_adjacency(edges)
    violations = find_violations(all_functions, adjacency, thresholds)
    return [violation_to_record(violation) for violation in violations]


def violation_identity(
    record: ViolationRecord,
) -> tuple[str, str, str, int, str]:
    """What makes two violation records the same finding.

    The call graphs of sibling files overlap, so one finding is reached
    more than once and reported more than once. Smell ID, file,
    function, line and detail together name it; severity and the fix
    reference follow from the smell ID and would only add ways for equal
    findings to look different.

    Example:
        >>> record = {"smell_id": "SMELL-C1", "severity": "CRITICAL",
        ...           "file": "m.py",
        ...           "function": "f", "line": 1,
        ...           "detail": "20 statements (threshold: 10)",
        ...           "fix_ref": "docs/transformations/T1.md"}
        >>> violation_identity(record)
        ('SMELL-C1', 'm.py', 'f', 1, '20 statements (threshold: 10)')
    """
    return (
        record["smell_id"],
        record["file"],
        record["function"],
        record["line"],
        record["detail"],
    )


def collect_single_file_violations(
    file_path: str, statement_threshold: int
) -> list[ViolationRecord]:
    """Collect the records of every detector that needs no call
    graph."""
    oversized_records = collect_oversized_functions(
        file_path, statement_threshold
    )
    mutation_records = collect_member_mutations(file_path)
    schema_dict_records = collect_schema_dict_returns(file_path)
    type_dispatch_records = collect_type_dispatches(file_path)
    return (
        oversized_records
        + mutation_records
        + schema_dict_records
        + type_dispatch_records
    )


def collect_all_violations(
    files: list[str],
    thresholds: RuleThresholds,
    project_root: str,
    max_depth: int,
) -> list[ViolationRecord]:
    """Collect deduplicated, path-normalized violation records for all
    files.

    Covers every detector. The parse cache is built once over the union
    of all files, so shared dependencies are parsed a single time rather
    than once per file.
    """
    cache = build_parse_cache(files, project_root)
    records: list[ViolationRecord] = []
    for file_path in files:
        records.extend(
            collect_single_file_violations(
                file_path, thresholds.statement_limit
            )
        )
        records.extend(
            collect_graph_violations(
                file_path, project_root, max_depth, thresholds, cache
            )
        )
    normalized_records = normalize_record_paths(records, project_root)
    return deduplicate_by_key(normalized_records, violation_identity)


def format_text_report(records: list[LeveledViolationRecord]) -> list[str]:
    """Format violation records as human-readable output lines.

    Examples:
        >>> format_text_report([])
        ['No violations found.']
        >>> record = {"smell_id": "SMELL-C1", "severity": "CRITICAL",
        ...           "file": "m.py",
        ...           "function": "f", "line": 1,
        ...           "detail": "20 statements",
        ...           "fix_ref": "docs/transformations/T1.md",
        ...           "level": "warn"}
        >>> for line in format_text_report([record]):
        ...     print(line)
        [SMELL-C1] CRITICAL warn  m.py:1  f
            20 statements
            fix: docs/transformations/T1.md
    """
    if not records:
        return [NO_VIOLATIONS_REPORT]
    output_lines: list[str] = []
    for record in records:
        location = f"{record['file']}:{record['line']}"
        output_lines.append(
            f"[{record['smell_id']}] {record['severity']} {record['level']}"
            f"  {location}  {record['function']}"
        )
        output_lines.append(f"    {record['detail']}")
        output_lines.append(f"    {FIX_LABEL} {record['fix_ref']}")
    return output_lines


def reported_records_of(
    records: list[ViolationRecord],
    exclude_patterns: list[str],
    levels: Mapping[SmellId, RuleLevel],
) -> list[LeveledViolationRecord]:
    """Return the records a run reports, each with its rule's level.

    A record is reported when its file is outside every exclude pattern
    and its rule is not ``off``.
    """
    kept_records = drop_excluded_records(records, exclude_patterns)
    return leveled_records(kept_records, levels)


def report_text(
    records: list[LeveledViolationRecord],
    output_format: Literal["text", "json"],
) -> str:
    """Render the violation records in the format the run asked for."""
    if output_format == "json":
        return render_json_report(records)
    return "\n".join(format_text_report(records))


def collect_quality_records(
    settings: QualityCheckSettings,
) -> list[LeveledViolationRecord]:
    """Check the selected files and return reportable records.

    Raises:
        RejectedArgument: A checker setting is invalid or a selected
            source file cannot be read or parsed.

    Example:
        >>> collect_quality_records(QualityCheckSettings(files=[]))
        []
    """
    rule_settings = configured_rule_settings(settings.config)
    max_depth = configured_max_depth(settings.budgets, settings.max_depth)
    project_root = resolve_path(settings.project_root)
    exclude_patterns = list(settings.exclude)
    analyzed_files = require_parsable_files(
        selected_python_files(settings.files, exclude_patterns, project_root)
    )
    collected_records = collect_all_violations(
        analyzed_files, rule_settings.thresholds, project_root, max_depth
    )
    return reported_records_of(
        collected_records, exclude_patterns, rule_settings.levels
    )


def main() -> None:
    """Entry point: run all detectors, print the report, exit 1 on a
    violation of an error rule."""
    settings = parse_arguments(sys.argv[1:])
    try:
        reported_records = collect_quality_records(settings)
    except RejectedArgument as rejection:
        exit_on_a_rejected_argument(rejection)
    print(report_text(reported_records, settings.format))
    _exit_on_errors(reported_records)


def _exit_on_errors(records: list[LeveledViolationRecord]) -> None:
    """Exit with status 1 if any record breaks an error rule."""
    if has_an_error(records):
        sys.exit(VIOLATIONS_FOUND_EXIT_CODE)


if __name__ == "__main__":
    main()
