"""Integration tests for the analyze_call_graph CLI (SMELL-C4 and
SMELL-H2).

Exercises the script end-to-end via subprocess: exit codes, violation
summary, entry-point flag, the language and budgets files, cross-file
resolution, and error output.
Uses temporary files.
"""

import json
import subprocess
import sys
import textwrap
from pathlib import Path

from language_file_fixtures import write_language_file_with_value

SCRIPT_MODULE = "python_quality_analysis.analyze_call_graph"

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

NESTING_DEPTH_TWO = """
def shallow():
    if flag_a:
        if flag_b:
            return 1
"""

NOISY_AND_QUIET = """
def noisy():
    if flag_a:
        if flag_b:
            if flag_c:
                return 1

def quiet():
    value = 1
    return value
"""

THREE_LEVEL_CHAIN = """
def level0():
    x = level1()
    return x

def level1():
    y = level2()
    return y

def level2():
    if flag_a:
        if flag_b:
            if flag_c:
                return 1
"""


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the CLI with the given arguments and capture its result."""
    return subprocess.run(
        [sys.executable, "-m", SCRIPT_MODULE, *args],
        capture_output=True,
        text=True,
    )


def _write(directory: Path, filename: str, source: str) -> str:
    """Write dedented source to a file and return its path as a
    string."""
    path = directory / filename
    path.write_text(textwrap.dedent(source), encoding="utf-8")
    return str(path)


class TestViolationDetection:
    def test_clean_file_exit_0_with_no_violations_message(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run(file_path)
        assert result.returncode == 0
        assert "No violations found" in result.stdout

    def test_deep_nesting_exit_1_with_h2(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run(file_path)
        assert result.returncode == 1
        assert "SMELL-H2" in result.stdout

    def test_delegation_chain_exit_1_with_c4(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "chain.py", DELEGATION_CHAIN)
        result = _run(file_path)
        assert result.returncode == 1
        assert "SMELL-C4" in result.stdout

    def test_violation_location_includes_path_and_lineno(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        stdout = _run(file_path).stdout
        assert (
            "deep.py:2" in stdout
        )  # `def deep` is on line 2 of the dedented source


class TestEntryPointFlag:
    def test_function_flag_scopes_to_clean_subtree(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "mixed.py", NOISY_AND_QUIET)
        assert _run(file_path, "--function", "quiet").returncode == 0

    def test_function_flag_scopes_to_violating_subtree(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "mixed.py", NOISY_AND_QUIET)
        result = _run(file_path, "--function", "noisy")
        assert result.returncode == 1
        assert "SMELL-H2" in result.stdout

    def test_nonexistent_entry_exits_1_with_message(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run(file_path, "--function", "does_not_exist")
        assert result.returncode == 1
        assert "No functions found" in result.stdout


class TestLanguageAndBudgetsFiles:
    def test_nesting_threshold_default_3_not_flagged_at_depth_2(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "shallow.py", NESTING_DEPTH_TWO)
        assert _run(file_path).returncode == 0

    def test_a_nesting_limit_of_2_flags_depth_2(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "shallow.py", NESTING_DEPTH_TWO)
        config = write_language_file_with_value(
            tmp_path, "SMELL-H2", "nesting_limit", 2
        )
        result = _run(file_path, "--config", config)
        assert result.returncode == 1
        assert "SMELL-H2" in result.stdout

    def test_max_depth_limits_traversal(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "levels.py", THREE_LEVEL_CHAIN)
        # The shipped depth reaches level2's deep nesting; a budget of 1
        # stops before it.
        budgets = tmp_path / "budgets.json"
        budgets.write_text('{"max_depth": 1}', encoding="utf-8")
        assert _run(file_path, "--function", "level0").returncode == 1
        assert (
            _run(
                file_path, "--function", "level0", "--budgets", str(budgets)
            ).returncode
            == 0
        )

    def test_the_max_depth_flag_exits_with_status_two(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run(file_path, "--max-depth", "1")
        assert result.returncode == 2
        assert "--budgets" in result.stderr


class TestCrossFileResolution:
    def test_project_root_resolves_cross_file_call(
        self, tmp_path: Path
    ) -> None:
        _write(
            tmp_path, "util.py", DEEP_NESTING.replace("def deep", "def helper")
        )
        main_path = _write(
            tmp_path,
            "main.py",
            "from util import helper\n\ndef run():\n"
            "    prefix = 1\n    return helper()\n",
        )
        result = _run(main_path, "--project-root", str(tmp_path))
        assert result.returncode == 1
        assert "SMELL-H2" in result.stdout
        assert "util.py" in result.stdout


class TestJsonFormat:
    def test_violations_emitted_as_json_records(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run(
            file_path, "--format", "json", "--project-root", str(tmp_path)
        )
        records = json.loads(result.stdout)["violations"]
        assert result.returncode == 1
        assert records[0]["smell_id"] == "SMELL-H2"
        assert records[0]["function"] == "deep"
        assert records[0]["fix_ref"].startswith("docs/transformations/")

    def test_file_paths_are_relative_to_project_root(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run(
            file_path, "--format", "json", "--project-root", str(tmp_path)
        )
        records = json.loads(result.stdout)["violations"]
        assert records[0]["file"] == "deep.py"

    def test_clean_file_emits_empty_violations_exit_0(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run(
            file_path, "--format", "json", "--project-root", str(tmp_path)
        )
        assert result.returncode == 0
        assert json.loads(result.stdout) == {"violations": []}

    def test_stdout_is_pure_json(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "chain.py", DELEGATION_CHAIN)
        result = _run(
            file_path, "--format", "json", "--project-root", str(tmp_path)
        )
        json.loads(result.stdout)
