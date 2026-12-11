"""Integration tests for the statement_counting CLI (SMELL-C1).

Exercises the script end-to-end via subprocess: exit codes, output
format, the shipped threshold and one a language file states, and
multi-file behavior. Uses temporary files.
"""

import json
import subprocess
import sys
from pathlib import Path

from language_file_fixtures import write_language_file_with_value

SCRIPT_MODULE = "python_quality_analysis.statement_counting"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the CLI with the given arguments and capture its result."""
    return subprocess.run(
        [sys.executable, "-m", SCRIPT_MODULE, *args],
        capture_output=True,
        text=True,
    )


def _function_source(name: str, statement_count: int) -> str:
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


class TestExitCodes:
    def test_all_functions_under_threshold_exit_0(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "ok.py", _function_source("small", 3))
        result = _run(file_path)
        assert result.returncode == 0

    def test_function_exceeding_threshold_exit_1(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "big.py", _function_source("big", 16))
        result = _run(file_path)
        assert result.returncode == 1
        assert "EXCEEDS" in result.stdout
        assert "big" in result.stdout


class TestThreshold:
    def test_default_threshold_is_10(self, tmp_path: Path) -> None:
        at_limit = _write(tmp_path, "at.py", _function_source("at_limit", 10))
        over_limit = _write(
            tmp_path, "over.py", _function_source("over_limit", 11)
        )
        assert _run(at_limit).returncode == 0
        assert _run(over_limit).returncode == 1

    def test_a_larger_statement_limit_relaxes(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "big.py", _function_source("big", 16))
        config = write_language_file_with_value(
            tmp_path, "SMELL-C1", "statement_limit", 20
        )
        assert _run(file_path, "--config", config).returncode == 0

    def test_a_smaller_statement_limit_tightens(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "small.py", _function_source("small", 6))
        config = write_language_file_with_value(
            tmp_path, "SMELL-C1", "statement_limit", 5
        )
        assert _run(file_path, "--config", config).returncode == 1

    def test_the_threshold_flag_is_not_an_option(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "big.py", _function_source("big", 16))
        assert _run(file_path, "--threshold", "20").returncode == 2


class TestMultipleFiles:
    def test_exit_1_if_any_file_violates(self, tmp_path: Path) -> None:
        clean = _write(tmp_path, "clean.py", _function_source("clean", 2))
        dirty = _write(tmp_path, "dirty.py", _function_source("dirty", 20))
        assert _run(clean, dirty).returncode == 1

    def test_exit_0_when_all_clean(self, tmp_path: Path) -> None:
        first = _write(tmp_path, "a.py", _function_source("a", 2))
        second = _write(tmp_path, "b.py", _function_source("b", 3))
        assert _run(first, second).returncode == 0


class TestOutput:
    def test_reports_name_count_status_and_line(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "big.py", _function_source("big", 16))
        stdout = _run(file_path).stdout
        assert "big" in stdout
        assert "16" in stdout
        assert "EXCEEDS" in stdout
        assert "(line 1)" in stdout

    def test_report_states_no_file_level_total(self, tmp_path: Path) -> None:
        # The report used to end with a per-file total in physical
        # lines, while every other number on it was a statement count.
        # #504 deleted that total rather than restating it in
        # statements, because the three questions in
        # docs/principles/cognitive_load.md are asked of functions and
        # none is asked of a file. One unit is now reported.
        file_path = _write(tmp_path, "ok.py", _function_source("small", 3))
        stdout = _run(file_path).stdout
        assert "small" in stdout
        assert "Total" not in stdout

    def test_file_with_no_functions_is_skipped_silently(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "empty.py", "value = 1\nother = 2\n")
        result = _run(file_path)
        assert result.returncode == 0
        assert result.stdout.strip() == ""


class TestJsonFormat:
    def test_exceeding_function_emits_c1_record(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "big.py", _function_source("big", 16))
        result = _run(file_path, "--format", "json")
        records = json.loads(result.stdout)["violations"]
        assert result.returncode == 1
        assert records[0]["smell_id"] == "SMELL-C1"
        assert records[0]["function"] == "big"
        assert records[0]["line"] == 1
        assert records[0]["detail"] == "16 statements (threshold: 10)"
        assert records[0]["fix_ref"].startswith("docs/transformations/")

    def test_clean_file_emits_empty_violations_exit_0(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "ok.py", _function_source("small", 3))
        result = _run(file_path, "--format", "json")
        assert result.returncode == 0
        assert json.loads(result.stdout) == {"violations": []}
