#!/usr/bin/env python3
"""CLI entry point for call graph analysis.

Runs the detectors that read a function's place in the call graph or
its own signature and body: delegation chains, parameter counts, nesting
depth and guard logic written as an expression. The rule each finding
breaks is named in the finding.

Usage:
    python -m python_quality_analysis.analyze_call_graph <file.py>
    [OPTIONS]

The thresholds are the parameters ``rules/python.json`` states, or the
ones in the language file ``--config`` names, which replaces it. How far
the call graph reaches is ``max_depth`` in ``analysis_budgets.json``, or
in the file ``--budgets`` names.

Examples:
    python -m python_quality_analysis.analyze_call_graph app.py
    python -m python_quality_analysis.analyze_call_graph routes.py \\
        --function handle_request
"""

import sys
from dataclasses import dataclass
from typing import Literal

import tyro
from tyro.conf import Positional

from python_quality_analysis.analysis_budgets import max_depth_from_arguments
from python_quality_analysis.call_graph_edges import build_adjacency
from python_quality_analysis.filesystem_paths import (
    relative_path,
    resolve_path,
)
from python_quality_analysis.function_analysis import FunctionInfo
from python_quality_analysis.graph_traversal import (
    CallGraph,
    CallGraphBuilder,
    build_parse_cache,
)
from python_quality_analysis.json_report import (
    normalize_record_paths,
    render_json_report,
    severity_of_smell,
    violation_to_record,
)
from python_quality_analysis.report_records import Violation
from python_quality_analysis.rule_registry import Severity
from python_quality_analysis.rule_thresholds import (
    rule_settings_from_argument,
)
from python_quality_analysis.tree_formatting import (
    TreeFormatter,
    find_root_functions,
)
from python_quality_analysis.violation_detection import find_violations

# Scripts read 1 as "violations found", apart from the status 2 a
# rejected argument exits with.
VIOLATIONS_FOUND_EXIT_CODE = 1
# An entry point that reaches no function is reported as a failed run,
# not as a clean one, so a misspelled entry point is never silent.
NO_FUNCTIONS_FOUND_EXIT_CODE = 1
FAILING_SEVERITIES: tuple[Severity, ...] = ("CRITICAL", "HIGH")


@dataclass(frozen=True)
class CallGraphSettings:
    """Build call graph and detect delegation/nesting violations."""

    file: Positional[str]
    """Python file to analyze."""
    function: str | None = None
    """Entry function name (default: every function in the file,
    including nested functions and methods)."""
    max_depth: int | None = None
    """Rejected: the budgets file states max_depth, so this flag would
    be a second source for it. Pass a budgets file with --budgets
    instead."""
    project_root: str = "."
    """Project root for imports."""
    format: Literal["text", "json"] = "text"
    """Output format (json emits machine-readable violation records)."""
    config: str | None = None
    """Language file to read the rule thresholds from, in place of the
    shipped rules/python.json."""
    budgets: str | None = None
    """Budgets file to read max_depth from, in place of the shipped
    analysis_budgets.json. max_depth is how many call steps to follow
    out from the entry function: callees of a function first reached at
    that depth are not traversed."""


def parse_arguments(args: list[str]) -> CallGraphSettings:
    """Parse command-line arguments for call graph analysis.

    No flag states a threshold: the language file is its one source.

    Example:
        >>> parse_arguments(["f.py", "--function", "run"]).function
        'run'
    """
    return tyro.cli(CallGraphSettings, args=args)


def _build_header(settings: CallGraphSettings) -> str:
    """Build the call graph output header line.

    Example:
        >>> _build_header(CallGraphSettings(file="f.py")).strip()
        '=== Call Graph: f.py ==='
    """
    header = f"=== Call Graph: {settings.file}"
    if settings.function:
        header += f"::{settings.function}"
    return header + " ===\n"


def print_tree_output(
    all_functions: dict[str, FunctionInfo],
    adjacency: dict[str, list[str]],
    settings: CallGraphSettings,
    nesting_limit: int,
) -> None:
    """Print the call graph header and tree."""
    print(_build_header(settings))
    project_root = resolve_path(settings.project_root)
    entry_path = resolve_path(settings.file)
    entry_relative_path = relative_path(entry_path, project_root)
    roots = find_root_functions(
        all_functions, adjacency, entry_relative_path, settings.function
    )
    formatter = TreeFormatter(all_functions, adjacency, nesting_limit)
    print(formatter.format(roots))


def print_json_results(violations: list[Violation], project_root: str) -> None:
    """Print violations as machine-readable JSON records with
    project-relative paths.

    Example:
        >>> print_json_results([], ".")
        {
          "violations": []
        }
    """
    records = normalize_record_paths(
        [violation_to_record(violation) for violation in violations],
        project_root,
    )
    print(render_json_report(records))


def print_violation_summary(
    violations: list[Violation],
    all_functions: dict[str, FunctionInfo],
    edges: list[tuple[str, str, int]],
) -> None:
    """Print the summary section with function/edge counts and
    violations.

    Example:
        >>> print_violation_summary([], {}, [])
        <BLANKLINE>
        --- Summary ---
        Functions visited: 0
        Edges: 0
        <BLANKLINE>
        No violations found.
    """
    print("\n--- Summary ---")
    print(f"Functions visited: {len(all_functions)}")
    print(f"Edges: {len(edges)}")
    for severity in ("CRITICAL", "HIGH"):
        _print_severity_group(violations, severity)
    if not violations:
        print("\nNo violations found.")


def _print_severity_group(violations: list[Violation], severity: str) -> None:
    """Print the header and entries of one severity level; silent when
    empty."""
    group = [
        v for v in violations if severity_of_smell(v.smell_id) == severity
    ]
    if not group:
        return
    print(f"\n--- {severity} ({len(group)}) ---")
    for violation in group:
        print(f"  [{violation.smell_id}] {violation.description}")
        print(
            f"       at: {violation.function}"
            f"  ({violation.file}:{violation.line})"
        )
        print(f"       {violation.details}")


def _load_call_graph(
    settings: CallGraphSettings,
    file_path: str,
    project_root: str,
    max_depth: int,
) -> CallGraph:
    """Build the call graph and exit if no functions were found."""
    cache = build_parse_cache([file_path], project_root)
    builder = CallGraphBuilder(project_root, max_depth, cache=cache)
    graph = builder.build(file_path, settings.function)
    _exit_if_empty(graph.functions, settings)
    return graph


def _entry_point_name(settings: CallGraphSettings) -> str:
    """The entry point a run started from, as written in a message to
    the user.

    Naming the function is what distinguishes "this file has no
    functions" from "this file has none by that name", so it is included
    when the run asked for one.

    Examples:
        >>> _entry_point_name(
        ...     parse_arguments(["m.py", "--function", "run"]))
        'm.py::run'
        >>> _entry_point_name(parse_arguments(["m.py"]))
        'm.py'
    """
    if not settings.function:
        return settings.file
    return f"{settings.file}::{settings.function}"


def _exit_if_empty(
    all_functions: dict[str, FunctionInfo], settings: CallGraphSettings
) -> None:
    """Exit with error if no functions were found from the entry
    point."""
    if all_functions:
        return
    print(
        f"No functions found from entry point: {_entry_point_name(settings)}"
    )
    sys.exit(NO_FUNCTIONS_FOUND_EXIT_CODE)


def print_text_results(
    graph: CallGraph,
    adjacency: dict[str, list[str]],
    violations: list[Violation],
    settings: CallGraphSettings,
    nesting_limit: int,
) -> None:
    """Print the call graph tree, then the violation summary beneath
    it."""
    print_tree_output(graph.functions, adjacency, settings, nesting_limit)
    print_violation_summary(violations, graph.functions, graph.edges)


def main() -> None:
    """Entry point: build call graph, report violations as text or
    JSON."""
    settings = parse_arguments(sys.argv[1:])
    thresholds = rule_settings_from_argument(settings.config).thresholds
    max_depth = max_depth_from_arguments(settings.budgets, settings.max_depth)
    project_root = resolve_path(settings.project_root)
    entry_path = resolve_path(settings.file)
    graph = _load_call_graph(settings, entry_path, project_root, max_depth)
    adjacency = build_adjacency(graph.edges)
    violations = find_violations(graph.functions, adjacency, thresholds)
    _print_report(
        settings, graph, adjacency, violations, thresholds.nesting_limit
    )
    _exit_on_violations(violations)


def _print_report(
    settings: CallGraphSettings,
    graph: CallGraph,
    adjacency: dict[str, list[str]],
    violations: list[Violation],
    nesting_limit: int,
) -> None:
    """Print the report in the format the settings asked for."""
    if settings.format == "json":
        print_json_results(violations, resolve_path(settings.project_root))
        return
    print_text_results(graph, adjacency, violations, settings, nesting_limit)


def _exit_on_violations(violations: list[Violation]) -> None:
    """Exit with status 1 if any violation of a failing severity was
    found."""
    if any(
        severity_of_smell(v.smell_id) in FAILING_SEVERITIES for v in violations
    ):
        sys.exit(VIOLATIONS_FOUND_EXIT_CODE)


if __name__ == "__main__":
    main()
