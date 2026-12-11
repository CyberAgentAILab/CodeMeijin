"""Integration tests for the check_quality combined CLI.

Exercises the wrapper end-to-end via subprocess: exit codes, combined
detection by several detectors over multiple files, JSON output shape,
path normalization, cross-file deduplication, path selection (directory
walking and --exclude), and the language and budgets files that replace
the shipped ones. Uses temporary files.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, NamedTuple

import pytest
from language_file_fixtures import (
    write_language_file_with_level,
    write_language_file_with_value,
    write_language_file_without,
    write_language_file_without_levels,
)

from markdown_structure.rendered_tree import rendered_tree, visible_text
from python_quality_analysis.language_derivation import RuleLevel

SCRIPT_MODULE = "python_quality_analysis.check_quality"
CHECKER_MANUAL = (
    Path(__file__).resolve().parents[2]
    / "src/python_quality_analysis/README.md"
)

CLEAN = """
def helper():
    value = 1
    return value

def caller():
    result = helper()
    return result
"""

DEEP_NESTING = """
def deep():
    if flag_a:
        if flag_b:
            if flag_c:
                return 1
"""

DELEGATION_CHAIN = """
def orchestrator():
    label = 1
    return wrapper()

def wrapper():
    return worker()

def worker():
    result = 2
    return result
"""

WIDE_SIGNATURE = """
def configure(host, port, user, password, timeout, retries):
    return host
"""

GUARD_TERNARY = """
def edited_path(tool_input: object):
    return tool_input.get("p") if isinstance(tool_input, dict) else ""
"""

MEMBER_MUTATION = """
class Counter:
    def __init__(self):
        self.count = 0

    def increment(self):
        self.count = 1
"""

IMPORTS_DEEP_NESTING = """
from leaf import deep

def entry():
    label = 1
    return deep()
"""


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the CLI with the given arguments and capture its result."""
    return subprocess.run(
        [sys.executable, "-m", SCRIPT_MODULE, *args],
        capture_output=True,
        text=True,
    )


def _oversized_source(name: str, statement_count: int) -> str:
    """Build a function with the given number of statements."""
    body = "\n".join(
        f"    value = {index}" for index in range(statement_count)
    )
    return f"def {name}():\n{body}\n"


def _write(directory: Path, filename: str, source: str) -> str:
    """Write source to a file and return its path as a string."""
    path = directory / filename
    path.write_text(source, encoding="utf-8")
    return str(path)


def _run_json(
    tmp_path: Path, *arguments: str
) -> tuple[list[dict[str, Any]], int]:
    """Run the CLI in JSON mode on the given paths and flags.

    Returns (violation records, exit code).
    """
    result = _run(
        *arguments, "--format", "json", "--project-root", str(tmp_path)
    )
    return json.loads(result.stdout)["violations"], result.returncode


class TestExitCodes:
    def test_clean_file_exit_0(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run(file_path, "--project-root", str(tmp_path))
        assert result.returncode == 0
        assert "No violations found." in result.stdout

    def test_any_violation_exit_1(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        assert _run(file_path, "--project-root", str(tmp_path)).returncode == 1


# Bytes a run cannot turn into a syntax tree: Python that does not
# parse, and a file that is not UTF-8.
UNPARSABLE_SOURCES = {
    "syntax-error": b"def broken(:\n",
    "not-utf-8": b"value = '\xff'\n",
}


class TestUnparsableSource:
    """A file the run cannot parse is a bad argument, not a violation.

    Exit 1 means "violations found", so a crash must not reach it:
    a caller that accepts exit 1 would read a failed run as a report.
    """

    @pytest.mark.parametrize("output_format", ["text", "json"])
    @pytest.mark.parametrize(
        "source", UNPARSABLE_SOURCES.values(), ids=UNPARSABLE_SOURCES.keys()
    )
    def test_exits_with_status_two(
        self, tmp_path: Path, source: bytes, output_format: str
    ) -> None:
        broken = tmp_path / "broken.py"
        broken.write_bytes(source)
        result = _run(
            str(broken),
            "--format",
            output_format,
            "--project-root",
            str(tmp_path),
        )
        assert result.returncode == 2
        assert result.stderr.startswith(f"error: {broken}: ")
        assert result.stdout == ""

    def test_a_clean_file_beside_it_does_not_hide_it(
        self, tmp_path: Path
    ) -> None:
        clean = _write(tmp_path, "clean.py", CLEAN)
        broken = _write(tmp_path, "broken.py", "def broken(:\n")
        result = _run(clean, broken, "--project-root", str(tmp_path))
        assert result.returncode == 2


class TestCombinedDetection:
    def test_detects_all_five_smells_across_files(
        self, tmp_path: Path
    ) -> None:
        big = _write(tmp_path, "big.py", _oversized_source("big", 16))
        deep = _write(tmp_path, "deep.py", DEEP_NESTING)
        chain = _write(tmp_path, "chain.py", DELEGATION_CHAIN)
        wide = _write(tmp_path, "wide.py", WIDE_SIGNATURE)
        guarded = _write(tmp_path, "guarded.py", GUARD_TERNARY)
        records, returncode = _run_json(
            tmp_path, big, deep, chain, wide, guarded
        )
        smell_ids = {record["smell_id"] for record in records}
        assert smell_ids == {
            "SMELL-C1",
            "SMELL-C4",
            "SMELL-H1",
            "SMELL-H2",
            "SMELL-H10",
        }
        assert returncode == 1

    def test_guard_ternary_record_points_at_t16(self, tmp_path: Path) -> None:
        guarded = _write(tmp_path, "guarded.py", GUARD_TERNARY)
        records, _ = _run_json(tmp_path, guarded)
        assert len(records) == 1
        assert records[0]["smell_id"] == "SMELL-H10"
        assert records[0]["severity"] == "HIGH"
        assert records[0]["line"] == 3
        assert records[0]["fix_ref"].endswith("/T16.md")

    def test_wide_signature_record_carries_parameter_count(
        self, tmp_path: Path
    ) -> None:
        wide = _write(tmp_path, "wide.py", WIDE_SIGNATURE)
        records, _ = _run_json(tmp_path, wide)
        assert len(records) == 1
        assert records[0]["smell_id"] == "SMELL-H1"
        assert records[0]["severity"] == "HIGH"
        assert records[0]["detail"] == "6 parameters (threshold: 5)"
        assert records[0]["fix_ref"].endswith("/T14.md")

    def test_file_paths_are_relative_to_project_root(
        self, tmp_path: Path
    ) -> None:
        deep = _write(tmp_path, "deep.py", DEEP_NESTING)
        records, _ = _run_json(tmp_path, deep)
        assert records[0]["file"] == "deep.py"

    def test_every_record_carries_a_fix_ref(self, tmp_path: Path) -> None:
        big = _write(tmp_path, "big.py", _oversized_source("big", 16))
        records, _ = _run_json(tmp_path, big)
        assert all(record["fix_ref"] for record in records)


class TestDeduplication:
    def test_violation_reachable_from_two_files_reported_once(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "deep.py", DEEP_NESTING)
        caller = _write(
            tmp_path,
            "caller.py",
            "from deep import deep\n\ndef entry():\n    return deep()\n",
        )
        records, _ = _run_json(tmp_path, caller, str(tmp_path / "deep.py"))
        nesting_records = [r for r in records if r["smell_id"] == "SMELL-H2"]
        assert len(nesting_records) == 1


class TestLanguageFile:
    def test_a_larger_statement_limit_relaxes(self, tmp_path: Path) -> None:
        big = _write(tmp_path, "big.py", _oversized_source("big", 16))
        config = write_language_file_with_value(
            tmp_path, "SMELL-C1", "statement_limit", 20
        )
        result = _run(big, "--config", config, "--project-root", str(tmp_path))
        assert result.returncode == 0

    def test_a_smaller_nesting_limit_tightens(self, tmp_path: Path) -> None:
        shallow = _write(
            tmp_path,
            "shallow.py",
            "def shallow():\n    if flag_a:\n        if flag_b:\n"
            "            return 1\n",
        )
        config = write_language_file_with_value(
            tmp_path, "SMELL-H2", "nesting_limit", 2
        )
        result = _run(
            shallow, "--config", config, "--project-root", str(tmp_path)
        )
        assert result.returncode == 1

    def test_a_smaller_parameter_limit_tightens(self, tmp_path: Path) -> None:
        narrow = _write(
            tmp_path, "narrow.py", "def narrow(a, b, c):\n    return a\n"
        )
        config = write_language_file_with_value(
            tmp_path, "SMELL-H1", "parameter_limit", 2
        )
        records, returncode = _run_json(tmp_path, narrow, "--config", config)
        assert returncode == 1
        details = [record["detail"] for record in records]
        assert details == ["3 parameters (threshold: 2)"]

    def test_an_invalid_language_file_exits_with_status_two(
        self, tmp_path: Path
    ) -> None:
        clean = _write(tmp_path, "clean.py", CLEAN)
        config = write_language_file_with_value(
            tmp_path, "SMELL-C1", "statement_limit", 0
        )
        result = _run(clean, "--config", config)
        assert result.returncode == 2
        assert result.stderr.startswith(f"error: {config}: ")

    def test_a_threshold_flag_is_not_an_option(self, tmp_path: Path) -> None:
        clean = _write(tmp_path, "clean.py", CLEAN)
        assert _run(clean, "--statement-threshold", "20").returncode == 2

    def test_a_larger_chain_limit_relaxes(self, tmp_path: Path) -> None:
        # entry -> forward -> work spans three functions: SMELL-C4 at
        # the shipped limit of 3, and not at a limit of 4.
        chain = _write(
            tmp_path,
            "chain.py",
            "def work():\n    value = 1\n    return value + 1\n\n"
            "def forward():\n    return work()\n\n"
            "def entry():\n    value = forward()\n    return value + 1\n",
        )
        config = write_language_file_with_value(
            tmp_path, "SMELL-C4", "chain_limit", 4
        )
        shipped_records, _ = _run_json(tmp_path, chain)
        relaxed_records, returncode = _run_json(
            tmp_path, chain, "--config", config
        )
        assert [r["smell_id"] for r in shipped_records] == ["SMELL-C4"]
        assert (relaxed_records, returncode) == ([], 0)


class TestBudgets:
    def test_a_budgets_file_sets_the_traversal_depth(
        self, tmp_path: Path
    ) -> None:
        # entry -> middle -> deep: deep is two call steps from the file
        # named, so a budget of one step never reaches its nesting.
        _write(tmp_path, "deep.py", DEEP_NESTING)
        _write(
            tmp_path,
            "middle.py",
            "from deep import deep\n\ndef middle():\n"
            "    value = deep()\n    return value + 1\n",
        )
        caller = _write(
            tmp_path,
            "caller.py",
            "from middle import middle\n\ndef entry():\n"
            "    value = middle()\n    return value + 1\n",
        )
        budgets = tmp_path / "budgets.json"
        budgets.write_text('{"max_depth": 1}', encoding="utf-8")
        deep_records, _ = _run_json(tmp_path, caller)
        shallow_records, _ = _run_json(
            tmp_path, caller, "--budgets", str(budgets)
        )
        assert [r["smell_id"] for r in deep_records] == ["SMELL-H2"]
        assert shallow_records == []

    def test_the_max_depth_flag_exits_with_status_two(
        self, tmp_path: Path
    ) -> None:
        clean = _write(tmp_path, "clean.py", CLEAN)
        result = _run(clean, "--max-depth", "3")
        assert result.returncode == 2
        assert "--budgets" in result.stderr


class TestTextOutput:
    def test_reports_smell_location_and_fix(self, tmp_path: Path) -> None:
        deep = _write(tmp_path, "deep.py", DEEP_NESTING)
        stdout = _run(deep, "--project-root", str(tmp_path)).stdout
        assert "[SMELL-H2]" in stdout
        assert "deep.py:2" in stdout
        assert "fix: docs/transformations/T3.md" in stdout


class TestJsonOutput:
    def test_clean_file_emits_empty_violations(self, tmp_path: Path) -> None:
        clean = _write(tmp_path, "clean.py", CLEAN)
        records, returncode = _run_json(tmp_path, clean)
        assert records == []
        assert returncode == 0

    def test_stdout_is_pure_json(self, tmp_path: Path) -> None:
        deep = _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run(
            deep, "--format", "json", "--project-root", str(tmp_path)
        )
        json.loads(result.stdout)


class TestPathSelection:
    def test_directory_argument_is_walked_for_python_files(
        self, tmp_path: Path
    ) -> None:
        package_directory = tmp_path / "package"
        package_directory.mkdir()
        _write(package_directory, "deep.py", DEEP_NESTING)
        records, exit_code = _run_json(tmp_path, str(tmp_path))
        assert exit_code == 1
        assert [record["file"] for record in records] == ["package/deep.py"]

    def test_pattern_naming_a_directory_excludes_the_files_under_it(
        self, tmp_path: Path
    ) -> None:
        fixtures_directory = tmp_path / "fixtures"
        fixtures_directory.mkdir()
        _write(fixtures_directory, "deep.py", DEEP_NESTING)
        records, exit_code = _run_json(
            tmp_path, str(tmp_path), "--exclude", "fixtures"
        )
        assert (records, exit_code) == ([], 0)

    def test_pattern_naming_files_excludes_only_the_matching_ones(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "violation_deep.py", DEEP_NESTING)
        _write(tmp_path, "checked_deep.py", DEEP_NESTING)
        records, exit_code = _run_json(
            tmp_path, str(tmp_path), "--exclude", "violation_*.py"
        )
        assert exit_code == 1
        assert [record["file"] for record in records] == ["checked_deep.py"]

    def test_exclude_removes_an_explicitly_named_path(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        records, exit_code = _run_json(
            tmp_path, file_path, "--exclude", "deep.py"
        )
        assert (records, exit_code) == ([], 0)

    def test_exclude_removes_a_file_reached_only_through_an_import(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "leaf.py", DEEP_NESTING)
        entry_path = _write(tmp_path, "entry.py", IMPORTS_DEEP_NESTING)
        records, exit_code = _run_json(
            tmp_path, entry_path, "--exclude", "leaf.py"
        )
        assert (records, exit_code) == ([], 0)

    def test_the_exclude_flag_repeats(self, tmp_path: Path) -> None:
        _write(tmp_path, "deep.py", DEEP_NESTING)
        _write(tmp_path, "wide.py", WIDE_SIGNATURE)
        records, exit_code = _run_json(
            tmp_path,
            str(tmp_path),
            "--exclude",
            "deep.py",
            "--exclude",
            "wide.py",
        )
        assert (records, exit_code) == ([], 0)


class LevelCase(NamedTuple):
    """One row of the level decision table: the level SMELL-H2 gets,
    whether the checked file breaks it, and what the run must do."""

    level: str
    is_violation_found: bool
    exit_code: int
    reported_levels: list[str]


LEVEL_TABLE_HEADERS = (
    "Rule level",
    "Violation found",
    "Violation reported",
    "Exit status",
)
TABLE_BOOLEANS = {"Yes": True, "No": False}


def _level_case_from_cells(cells: list[str]) -> LevelCase:
    """Read one rule-level case from the manual's decision table."""
    level, found, reported, status = cells
    return LevelCase(
        level,
        TABLE_BOOLEANS[found],
        int(status),
        [level] if TABLE_BOOLEANS[reported] else [],
    )


def _documented_level_cases() -> list[LevelCase]:
    """Read the published expectations used by both CLI report tests."""
    tree = rendered_tree(CHECKER_MANUAL.read_text(encoding="utf-8"))
    tables = [
        table
        for table in tree.iter("table")
        if tuple(map(visible_text, table.iterfind("thead/tr/th")))
        == LEVEL_TABLE_HEADERS
    ]
    assert len(tables) == 1, f"{CHECKER_MANUAL}: expected one rule-level table"
    return [
        _level_case_from_cells(list(map(visible_text, row)))
        for row in tables[0].iterfind("tbody/tr")
    ]


LEVEL_DECISION_TABLE = _documented_level_cases()


def test_documented_level_table_covers_every_case_once() -> None:
    cases = [
        (case.level, case.is_violation_found) for case in LEVEL_DECISION_TABLE
    ]
    assert sorted(cases) == sorted(
        (level.value, is_violation_found)
        for level in RuleLevel
        for is_violation_found in (False, True)
    )


def _source_for(is_violation_found: bool) -> str:
    """Return a source that breaks SMELL-H2, or one that breaks
    nothing."""
    if is_violation_found:
        return DEEP_NESTING
    return CLEAN


def _case_name(case: LevelCase) -> str:
    """Name a decision table row for the test report."""
    found = "found" if case.is_violation_found else "clean"
    return f"{case.level}-{found}"


class TestRuleLevels:
    @pytest.mark.parametrize("case", LEVEL_DECISION_TABLE, ids=_case_name)
    def test_the_json_report_and_exit_code_follow_the_level(
        self, tmp_path: Path, case: LevelCase
    ) -> None:
        checked = _write(
            tmp_path, "checked.py", _source_for(case.is_violation_found)
        )
        config = write_language_file_with_level(
            tmp_path, "SMELL-H2", case.level
        )
        records, exit_code = _run_json(tmp_path, checked, "--config", config)
        assert [record["level"] for record in records] == (
            case.reported_levels
        )
        assert exit_code == case.exit_code

    @pytest.mark.parametrize("case", LEVEL_DECISION_TABLE, ids=_case_name)
    def test_the_text_report_and_exit_code_follow_the_level(
        self, tmp_path: Path, case: LevelCase
    ) -> None:
        checked = _write(
            tmp_path, "checked.py", _source_for(case.is_violation_found)
        )
        config = write_language_file_with_level(
            tmp_path, "SMELL-H2", case.level
        )
        result = _run(
            checked, "--config", config, "--project-root", str(tmp_path)
        )
        headers = [
            line for line in result.stdout.splitlines() if line.startswith("[")
        ]
        assert headers == [
            f"[SMELL-H2] HIGH {level}  checked.py:2  deep"
            for level in case.reported_levels
        ]
        assert result.returncode == case.exit_code

    def test_an_error_violation_fails_a_run_that_also_warns(
        self, tmp_path: Path
    ) -> None:
        _write(tmp_path, "deep.py", DEEP_NESTING)
        _write(tmp_path, "wide.py", WIDE_SIGNATURE)
        config = write_language_file_with_level(tmp_path, "SMELL-H2", "warn")
        records, exit_code = _run_json(
            tmp_path, str(tmp_path), "--config", config
        )
        assert sorted(
            (record["smell_id"], record["level"]) for record in records
        ) == [("SMELL-H1", "error"), ("SMELL-H2", "warn")]
        assert exit_code == 1

    def test_a_file_without_levels_fails_on_every_checked_rule(
        self, tmp_path: Path
    ) -> None:
        deep = _write(tmp_path, "deep.py", DEEP_NESTING)
        config = write_language_file_without_levels(tmp_path)
        records, exit_code = _run_json(tmp_path, deep, "--config", config)
        assert [record["level"] for record in records] == ["error"]
        assert exit_code == 1

    def test_a_rule_the_file_does_not_check_keeps_the_default_level(
        self, tmp_path: Path
    ) -> None:
        # The detectors still run for a rule a --config file leaves out
        # of checked_rules; its records must not crash the run.
        mutating = _write(tmp_path, "mutating.py", MEMBER_MUTATION)
        config = write_language_file_without(tmp_path, "SMELL-C3")
        records, exit_code = _run_json(tmp_path, mutating, "--config", config)
        assert [
            (record["smell_id"], record["level"]) for record in records
        ] == [("SMELL-C3", "error")]
        assert exit_code == 1

    @pytest.mark.parametrize("level", ["loud", "Warn", 1, None])
    def test_an_unknown_level_exits_two_naming_it_and_the_file(
        self, tmp_path: Path, level: object
    ) -> None:
        clean = _write(tmp_path, "clean.py", CLEAN)
        config = write_language_file_with_level(tmp_path, "SMELL-H2", level)
        result = _run(clean, "--config", config)
        assert result.returncode == 2
        assert result.stderr.startswith(f"error: {config}: ")
        assert f"the level {json.dumps(level)}" in result.stderr
