#!/usr/bin/env python3
"""Count the steps each function in a Python file asks a reader to hold.

A step is one statement the reader walks, so nothing a formatter
controls is counted: wrapping one call across four lines leaves the
count where it was, and a closing delimiter, a decorator, a comment and
a blank line are not statements at all. A comment costs nothing because
it is not a statement to begin with, and the prose clause puts a plain
string literal on the same footing, so a docstring costs nothing and
which of the two an author chose does not move the count. A nested def
or class costs one, its name standing for a body measured on its own.

The count is specified by the reference model in
``spec/statement_count.py``, a recursive definition covering every
function. The functions below implement its clauses, and
``tests/python_quality_analysis/test_statement_count_differential.py``
compares the two. The model is upstream of this code: where they
disagree, it is right.


Usage:
    python -m python_quality_analysis.statement_counting \
        <file.py> [file2.py ...] [OPTIONS]

The threshold is ``SMELL-C1``'s ``statement_limit`` in
``rules/python.json``, or in the language file ``--config`` names, which
replaces it.

Exit code 1 if any function exceeds the threshold.
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from typing import Annotated, Literal

import tyro
from tyro.conf import Positional

from python_quality_analysis.filesystem_paths import at_least_one_path
from python_quality_analysis.json_report import (
    oversized_function_record,
    render_json_report,
)
from python_quality_analysis.report_records import (
    FunctionStatementCount,
    ViolationRecord,
)
from python_quality_analysis.rule_thresholds import (
    rule_settings_from_argument,
)

_NEW_SCOPE_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_CLAUSE_BODY_ATTRS = ("body", "orelse", "finalbody")
_CLAUSE_HOLDER_ATTRS = ("handlers", "cases")


def count_function_statements(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> int:
    """Count the statements in a single function body.

    Implements ``spec.statement_count.count_of_function``, which fixes
    the count of every function. The examples below are anchors for that
    rule, not a second statement of it.

    A docstring and a comment are not steps, and neither is the wrapping
    a formatter chose for one long call:

        >>> import ast
        >>> source = (
        ...     "def clamp(value, limit):\\n"
        ...     "    '''Return value, capped at limit.'''\\n"
        ...     "    # the cap is inclusive\\n"
        ...     "    return min(\\n"
        ...     "        value,\\n"
        ...     "        limit,\\n"
        ...     "    )\\n"
        ... )
        >>> count_function_statements(ast.parse(source).body[0])
        1

    A nested definition costs one, whatever its body holds:

        >>> source = (
        ...     "def outer(rows):\\n"
        ...     "    def total(row):\\n"
        ...     "        counted = 0\\n"
        ...     "        for cell in row:\\n"
        ...     "            counted += cell\\n"
        ...     "        return counted\\n"
        ...     "    return [total(row) for row in rows]\\n"
        ... )
        >>> count_function_statements(ast.parse(source).body[0])
        2
    """
    # The sum, not the maximum: two sibling statements are two things to
    # read, which is what makes this a different question from nesting
    # depth.
    return sum(_count_statement(statement) for statement in node.body)


def _count_statement(statement: ast.stmt) -> int:
    """Count one statement and everything its own clauses hold.

    Implements ``count_of_statement`` of the SMELL-C1 reference model. A
    nested scope stops the recursion at one, prose costs nothing, and
    every other statement is one step plus whatever it encloses.
    """
    if isinstance(statement, _NEW_SCOPE_TYPES):
        return 1
    if _is_prose(statement):
        return 0
    nested = _nested_statements(statement)
    return 1 + sum(_count_statement(inner) for inner in nested)


def _is_prose(statement: ast.stmt) -> bool:
    """Return whether a statement is a bare string literal and nothing
    else.

    Implements ``is_prose`` of the reference model, whose clause is that
    prose costs nothing. The test is deliberately positional-free: the
    model charges nothing for a string literal wherever it sits, so
    asking whether this one is the *first* statement of a
    docstring-eligible container would be a rule the model does not
    have.

        >>> body = ast.parse("'Return the total.'\\nreturn 1\\n").body
        >>> [_is_prose(statement) for statement in body]
        [True, False]

    A string that is *used* is an operand of a step, not prose:

        >>> _is_prose(ast.parse('label = "total"').body[0])
        False
    """
    if not isinstance(statement, ast.Expr):
        return False
    return isinstance(statement.value, ast.Constant) and isinstance(
        statement.value.value, str
    )


def _nested_statements(statement: ast.stmt) -> list[ast.stmt]:
    """Return the statements the clauses of one statement enclose.

    ``except`` and ``case`` are clauses rather than statements, so they
    add nothing themselves and their bodies are reached through them.
    That is what makes a twelve-case dispatch cost its case bodies and
    one for the ``match``.
    """
    own_bodies = [
        getattr(statement, name, None) for name in _CLAUSE_BODY_ATTRS
    ]
    held_bodies = [
        getattr(clause, "body", None) for clause in _clause_holders(statement)
    ]
    return [
        nested
        for body in own_bodies + held_bodies
        for nested in _statement_list(body)
    ]


def _clause_holders(statement: ast.stmt) -> list[ast.AST]:
    """Return the except handlers and match cases one statement
    opens."""
    holders: list[ast.AST] = []
    for attribute_name in _CLAUSE_HOLDER_ATTRS:
        holders.extend(getattr(statement, attribute_name, None) or ())
    return holders


def _statement_list(candidate: object) -> list[ast.stmt]:
    """Return candidate when it is a list of statements, and []
    otherwise."""
    if not isinstance(candidate, list):
        return []
    return [item for item in candidate if isinstance(item, ast.stmt)]


def build_function_result(
    node: ast.FunctionDef | ast.AsyncFunctionDef, threshold: int
) -> FunctionStatementCount:
    """Build a result dict for a single function's statement count.

    Example:
        >>> import ast
        >>> source = "def f(x):\\n    y = x + 1\\n    return y\\n"
        >>> node = ast.parse(source).body[0]
        >>> build_function_result(node, threshold=1)
        {'name': 'f', 'line': 1, 'statements': 2, 'exceeds': True}
    """
    statement_count = count_function_statements(node)
    return {
        "name": node.name,
        "line": node.lineno,
        "statements": statement_count,
        "exceeds": statement_count > threshold,
    }


def analyze_functions(
    tree: ast.Module, threshold: int
) -> list[FunctionStatementCount]:
    """Analyze all functions in a pre-parsed AST and return their
    counts.

    Example:
        >>> import ast
        >>> source = "def a():\\n    pass\\n\\ndef b():\\n    pass\\n"
        >>> results = analyze_functions(ast.parse(source), 10)
        >>> [result["name"] for result in results]
        ['a', 'b']
    """
    return [
        build_function_result(node, threshold)
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def analyze_file(
    file_path: str, threshold: int
) -> list[FunctionStatementCount]:
    """Read a file and return one statement count per function it
    defines."""
    with open(file_path, encoding="utf-8") as file_handle:
        source = file_handle.read()
    tree = ast.parse(source)
    return analyze_functions(tree, threshold)


def format_file_report(
    file_path: str, results: list[FunctionStatementCount]
) -> list[str]:
    """Format analysis results for a single file into output lines.

    Returns a header (file path plus column titles) followed by one row
    per function, sorted by descending count; offenders are marked
    ``>>``.

    Example:
        >>> report = format_file_report("m.py", [
        ...     {"name": "big", "line": 1, "statements": 20,
        ...      "exceeds": True}])
        >>> report[0]
        '\\nm.py'
        >>> report[3].split()
        ['>>', 'big', '20', 'EXCEEDS', '(line', '1)']
    """
    output_lines = [
        f"\n{file_path}",
        f"  {'Function':<40} {'Stmts':>5}  {'Status'}",
        f"  {'-' * 54}",
    ]
    sorted_results = sorted(results, key=lambda result: -result["statements"])
    for result in sorted_results:
        marker = ">>" if result["exceeds"] else "  "
        status = "EXCEEDS" if result["exceeds"] else "ok"
        output_lines.append(
            f"{marker} {result['name']:<40} {result['statements']:>5}"
            f"  {status}  (line {result['line']})"
        )
    return output_lines


# Scripts read 1 as "violations found", apart from the status 2 a
# rejected argument exits with.
VIOLATIONS_FOUND_EXIT_CODE = 1


@dataclass(frozen=True)
class StatementCountSettings:
    """Count the statements each function in Python files holds."""

    files: Annotated[
        Positional[list[str]], tyro.conf.arg(constructor=at_least_one_path)
    ]
    """Python files to analyze."""
    format: Literal["text", "json"] = "text"
    """Output format (json emits machine-readable violation records)."""
    config: str | None = None
    """Language file to read the SMELL-C1 statement limit from, in place
    of the shipped rules/python.json."""


def parse_arguments(args: list[str]) -> StatementCountSettings:
    """Parse CLI arguments into the settings this command reads.

    Each value is a named, typed field. No flag states a threshold: the
    language file is its one source.

    Example:
        >>> parse_arguments(["a.py", "--format", "json"]).format
        'json'
    """
    return tyro.cli(StatementCountSettings, args=args)


def collect_oversized_records(
    file_paths: list[str], threshold: int
) -> list[ViolationRecord]:
    """Collect SMELL-C1 JSON records for all functions exceeding the
    threshold."""
    records: list[ViolationRecord] = []
    for file_path in file_paths:
        results = analyze_file(file_path, threshold)
        records.extend(
            oversized_function_record(file_path, result, threshold)
            for result in results
            if result["exceeds"]
        )
    return records


def print_json_report(file_paths: list[str], threshold: int) -> bool:
    """Print the JSON report; return True if any function exceeds the
    threshold."""
    records = collect_oversized_records(file_paths, threshold)
    print(render_json_report(records))
    return bool(records)


def _print_file_text_report(file_path: str, threshold: int) -> bool:
    """Print one file's text report; return True if any function
    exceeds."""
    results = analyze_file(file_path, threshold)
    if not results:
        return False
    for line in format_file_report(file_path, results):
        print(line)
    return any(result["exceeds"] for result in results)


def print_text_report(file_paths: list[str], threshold: int) -> bool:
    """Print per-file text reports; return True if any function
    exceeds."""
    any_exceeds = False
    for file_path in file_paths:
        any_exceeds = (
            _print_file_text_report(file_path, threshold) or any_exceeds
        )
    if any_exceeds:
        print(f"\nThreshold: {threshold} statements")
    return any_exceeds


def main() -> None:
    """Entry point: analyze files and report per-function statement
    counts."""
    settings = parse_arguments(sys.argv[1:])
    thresholds = rule_settings_from_argument(settings.config).thresholds
    if settings.format == "json":
        _exit_on_violations(
            print_json_report(settings.files, thresholds.statement_limit)
        )
        return
    _exit_on_violations(
        print_text_report(settings.files, thresholds.statement_limit)
    )


def _exit_on_violations(has_violations: bool) -> None:
    """Exit with status 1 if violations were found."""
    if has_violations:
        sys.exit(VIOLATIONS_FOUND_EXIT_CODE)


if __name__ == "__main__":
    main()
