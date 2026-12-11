"""Compare documented reports with checker output."""

import subprocess
import sys
from io import StringIO
from pathlib import Path

import pytest
from pytest_codeblocks import extract_from_buffer

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_GUIDE = REPOSITORY_ROOT / "examples/quality-analysis/README.md"
FIXTURE_PATH = (
    "examples/quality-analysis/smell_h2_deep_nesting/violation_nested_if.py"
)
CHECKER_MODULE = "python_quality_analysis.check_quality"


def _example_block(document: Path, heading: str, language: str) -> str:
    """Read the first block in the section with the given heading."""
    markdown = document.read_text(encoding="utf-8")
    section = markdown.split(heading + "\n", 1)[1].split("\n## ", 1)[0]
    blocks = extract_from_buffer(StringIO(section))
    return next(block.code for block in blocks if block.syntax == language)


def _checker_output(directory: Path, *arguments: str) -> str:
    """Return the checker report for the documented input."""
    result = subprocess.run(
        [sys.executable, "-m", CHECKER_MODULE, *arguments],
        cwd=directory,
        capture_output=True,
        text=True,
    )
    assert result.stdout, result.stderr
    return result.stdout


def test_readme_text_report_matches_checker(tmp_path: Path) -> None:
    readme = REPOSITORY_ROOT / "README.md"
    heading = "## See it work"
    source = _example_block(readme, heading, "python")
    (tmp_path / "orders.py").write_text(source, encoding="utf-8")
    assert _checker_output(tmp_path, "orders.py") == _example_block(
        readme, heading, "text"
    )


@pytest.mark.parametrize("report_format", ["text", "json"])
def test_fixture_guide_report_matches_checker(report_format: str) -> None:
    actual = _checker_output(
        REPOSITORY_ROOT, FIXTURE_PATH, "--format", report_format
    )
    assert actual == _example_block(
        FIXTURE_GUIDE, "## Understanding the output", report_format
    )
