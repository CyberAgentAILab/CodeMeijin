"""Integration tests for the claude_code_hook PostToolUse adapter.

Exercises the hook end-to-end via subprocess with synthesized
PostToolUse event JSON on stdin: exit codes (0 silent / 2 feedback),
stderr report content, forwarding of the hook's own arguments to the
checker, and the skip paths (non-Python files, missing files, malformed
events). Uses temporary files.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from language_file_fixtures import write_language_file_with_level

from python_quality_analysis.hook_quality_report import quality_report

SCRIPT_MODULE = "python_quality_analysis.claude_code_hook"

VIOLATION_FEEDBACK_EXIT_CODE = 2

DEEP_NESTING = """
def deep():
    if flag_a:
        if flag_b:
            if flag_c:
                return 1
"""

CLEAN = """
def small():
    return 1
"""


def _run_hook(
    event_json: str, project_root: str = ".", *hook_arguments: str
) -> subprocess.CompletedProcess[str]:
    """Run the hook with the given event JSON on stdin and capture its
    result."""
    return subprocess.run(
        [sys.executable, "-m", SCRIPT_MODULE, *hook_arguments],
        input=event_json,
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": project_root},
    )


def _event_for(file_path: str) -> str:
    """Build a PostToolUse event JSON payload for an edited file."""
    return json.dumps(
        {"tool_name": "Edit", "tool_input": {"file_path": file_path}}
    )


def _write(directory: Path, filename: str, source: str) -> str:
    """Write source to a file and return its path as a string."""
    path = directory / filename
    path.write_text(source, encoding="utf-8")
    return str(path)


def _run_hook_without_bundled_files(
    project_root: Path, file_name: str
) -> subprocess.CompletedProcess[str]:
    file_path = _write(project_root, file_name, CLEAN)
    entry_point = (
        "from pathlib import Path\n"
        "from runpy import run_module\n"
        "from unittest.mock import patch\n"
        "with patch('importlib.resources.files', return_value=Path.cwd()):\n"
        f"    run_module({SCRIPT_MODULE!r}, run_name='__main__')\n"
    )
    return subprocess.run(
        [sys.executable, "-I", "-c", entry_point],
        input=_event_for(file_path),
        cwd=project_root,
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project_root)},
    )


class TestViolationFeedback:
    def test_violating_file_exits_2_with_report_on_stderr(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run_hook(_event_for(file_path), str(tmp_path))
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert "[SMELL-H2]" in result.stderr
        assert "fix: docs/transformations/T3.md" in result.stderr

    def test_relative_file_path_is_resolved_against_project_root(
        self, tmp_path: Path
    ) -> None:
        # Claude Code may pass a project-relative path; it must resolve
        # against CLAUDE_PROJECT_DIR, not the hook's cwd, or a valid
        # edit is skipped.
        _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run_hook(_event_for("deep.py"), str(tmp_path))
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert "[SMELL-H2]" in result.stderr

    @pytest.mark.parametrize("output_format", ["text", "json"])
    def test_clean_file_exits_0_silently(
        self, tmp_path: Path, output_format: str
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run_hook(
            _event_for(file_path), str(tmp_path), "--format", output_format
        )
        assert result.returncode == 0
        assert result.stderr == ""

    def test_checker_crash_surfaces_as_feedback(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "broken.py", "def broken(:\n    pass\n")
        result = _run_hook(_event_for(file_path), str(tmp_path))
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert "SyntaxError" in result.stderr

    def test_clean_file_with_syntax_warning_is_silent(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "escape.py", 'value = "\\q"\n')
        result = _run_hook(_event_for(file_path), str(tmp_path))
        assert (result.returncode, result.stdout, result.stderr) == (0, "", "")

    def test_missing_bundled_files_become_feedback(
        self, tmp_path: Path
    ) -> None:
        result = _run_hook_without_bundled_files(tmp_path, "clean.py")
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert result.stdout == ""
        assert "FileNotFoundError" in result.stderr
        assert "analysis_budgets.json" in result.stderr


def test_unexpected_checker_failure_becomes_feedback(tmp_path: Path) -> None:
    file_path = _write(tmp_path, "clean.py", CLEAN)
    with patch(
        "python_quality_analysis.check_quality.collect_quality_records",
        side_effect=RuntimeError("checker failed"),
    ):
        report = quality_report([file_path], str(tmp_path), [])
    assert report.startswith("Traceback (most recent call last):")
    assert report.endswith("RuntimeError: checker failed\n")


class TestSkippedEvents:
    def test_non_python_edit_skips_checker_with_missing_bundled_files(
        self, tmp_path: Path
    ) -> None:
        result = _run_hook_without_bundled_files(tmp_path, "notes.md")
        assert (result.returncode, result.stdout, result.stderr) == (0, "", "")

    def test_non_python_file_is_skipped(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "notes.md", "# notes")
        result = _run_hook(_event_for(file_path), str(tmp_path))
        assert result.returncode == 0
        assert result.stderr == ""

    def test_missing_file_is_skipped(self, tmp_path: Path) -> None:
        result = _run_hook(
            _event_for(str(tmp_path / "missing.py")), str(tmp_path)
        )
        assert result.returncode == 0
        assert result.stderr == ""

    def test_malformed_event_json_is_skipped(self) -> None:
        result = _run_hook("not json at all")
        assert result.returncode == 0
        assert result.stderr == ""

    def test_event_without_file_path_is_skipped(self) -> None:
        result = _run_hook(
            '{"tool_name": "Bash", "tool_input": {"command": "ls"}}'
        )
        assert result.returncode == 0


class TestForwardedArguments:
    @pytest.mark.parametrize(
        ("argument", "diagnostic", "detail"),
        [
            ("--help", "usage:", "check_quality.py"),
            ("--unknown-option", "Unrecognized options", "--unknown-option"),
        ],
    )
    def test_argument_diagnostics_become_feedback(
        self, tmp_path: Path, argument: str, diagnostic: str, detail: str
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        result = _run_hook(_event_for(file_path), str(tmp_path), argument)
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert result.stdout == ""
        assert diagnostic in result.stderr
        assert detail in result.stderr

    @pytest.mark.parametrize("output_format", ["text", "json"])
    def test_excluded_edited_file_produces_no_feedback(
        self, tmp_path: Path, output_format: str
    ) -> None:
        fixtures_directory = tmp_path / "fixtures"
        fixtures_directory.mkdir()
        file_path = _write(fixtures_directory, "deep.py", DEEP_NESTING)
        result = _run_hook(
            _event_for(file_path),
            str(tmp_path),
            "--exclude",
            "fixtures/**",
            "--format",
            output_format,
        )
        assert result.returncode == 0
        assert result.stderr == ""

    def test_a_file_outside_the_excluded_paths_still_gets_feedback(
        self, tmp_path: Path
    ) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        result = _run_hook(
            _event_for(file_path), str(tmp_path), "--exclude", "fixtures/**"
        )
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert "SMELL-H2" in result.stderr


class TestRuleLevels:
    def test_a_warn_violation_is_fed_back_as_well(
        self, tmp_path: Path
    ) -> None:
        # The checker exits 0 on a warn violation, so the hook must not
        # read a 0 as "nothing to say".
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        config = write_language_file_with_level(tmp_path, "SMELL-H2", "warn")
        result = _run_hook(
            _event_for(file_path), str(tmp_path), "--config", config
        )
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        assert "[SMELL-H2] HIGH warn" in result.stderr

    def test_json_warn_violation_is_fed_back(self, tmp_path: Path) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        config = write_language_file_with_level(tmp_path, "SMELL-H2", "warn")
        result = _run_hook(
            _event_for(file_path),
            str(tmp_path),
            "--config",
            config,
            "--format",
            "json",
        )
        assert result.returncode == VIOLATION_FEEDBACK_EXIT_CODE
        records = json.loads(result.stderr)["violations"]
        assert len(records) == 1
        assert records[0]["smell_id"] == "SMELL-H2"
        assert records[0]["level"] == "warn"

    @pytest.mark.parametrize("level", ["error", "warn", "off"])
    def test_a_clean_file_is_silent_at_every_level(
        self, tmp_path: Path, level: str
    ) -> None:
        file_path = _write(tmp_path, "clean.py", CLEAN)
        config = write_language_file_with_level(tmp_path, "SMELL-H2", level)
        result = _run_hook(
            _event_for(file_path), str(tmp_path), "--config", config
        )
        assert (result.returncode, result.stderr) == (0, "")

    @pytest.mark.parametrize("output_format", ["text", "json"])
    def test_an_off_violation_is_silent(
        self, tmp_path: Path, output_format: str
    ) -> None:
        file_path = _write(tmp_path, "deep.py", DEEP_NESTING)
        config = write_language_file_with_level(tmp_path, "SMELL-H2", "off")
        result = _run_hook(
            _event_for(file_path),
            str(tmp_path),
            "--config",
            config,
            "--format",
            output_format,
        )
        assert (result.returncode, result.stderr) == (0, "")
