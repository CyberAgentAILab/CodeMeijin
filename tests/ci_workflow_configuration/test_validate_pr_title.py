"""Exercise the title check against a caller checkout and PR events."""

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

GITHUB_DIRECTORY = Path(__file__).resolve().parents[2] / ".github"
ACTION_DIRECTORY = GITHUB_DIRECTORY / "actions" / "validate-pr-title"
WORKFLOW_DIRECTORY = GITHUB_DIRECTORY / "workflows"


@pytest.fixture
def caller_checkout(tmp_path: Path) -> Path:
    config = {
        "packages": {
            ".": {
                "changelog-sections": [
                    {"type": "docs"},
                    {"type": "fix"},
                    {"type": "feat"},
                    {"type": "custom"},
                ]
            }
        }
    }
    (tmp_path / "release-please-config.json").write_text(
        json.dumps(config), encoding="utf-8"
    )
    return tmp_path


def _run_title_check(
    checkout: Path, title: str
) -> subprocess.CompletedProcess[str]:
    action = yaml.safe_load(
        (ACTION_DIRECTORY / "action.yml").read_text(encoding="utf-8")
    )
    (step,) = action["runs"]["steps"]
    assert step["env"]["PR_TITLE"] == "${{ github.event.pull_request.title }}"
    return subprocess.run(
        ["bash", "-e", "-c", step["run"]],
        cwd=checkout,
        env=os.environ
        | {"GITHUB_ACTION_PATH": str(ACTION_DIRECTORY), "PR_TITLE": title},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    ("title", "expected_status"),
    [
        ("docs: update setup", 0),
        ("fix(parser): handle empty input", 0),
        ("feat(api)!: remove the legacy endpoint", 0),
        ("feat!: remove the legacy endpoint", 0),
        ("custom: use caller's configured type", 0),
        ("Update setup", 1),
        ("docs:", 1),
        ("docs:   ", 1),
        ("docs:update setup", 1),
        ("perf: improve parsing", 1),
        ("fixup! feat: add a feature", 1),
        ('Revert "feat: add a feature"', 1),
        ("", 1),
    ],
)
def test_title_check(
    caller_checkout: Path, title: str, expected_status: int
) -> None:
    result = _run_title_check(caller_checkout, title)
    assert result.returncode == expected_status, result.stderr


def test_title_edit_clears_failure(caller_checkout: Path) -> None:
    workflow = yaml.load(
        (WORKFLOW_DIRECTORY / "validate-pr-title.yml").read_text(
            encoding="utf-8"
        ),
        Loader=yaml.BaseLoader,
    )
    assert {"opened", "reopened", "edited", "synchronize"} <= set(
        workflow["on"]["pull_request"]["types"]
    )
    failed = _run_title_check(caller_checkout, "Update setup")
    assert failed.returncode == 1
    assert "<type>[(<scope>)][!]: <description>" in failed.stderr
    assert "fix(parser): handle empty input" in failed.stderr
    passed = _run_title_check(caller_checkout, "docs: update setup")
    assert passed.returncode == 0, passed.stderr
