"""Exercise permission checks against temporary workflow directories."""

import subprocess
import sys
from pathlib import Path

from ci_workflow_configuration.check_workflow_permissions import (
    discovery_complaints,
    stale_exemption_complaints,
    undeclared_permission_complaints,
    workflow_files,
    workflows_bound_by_the_rule,
)

DECLARED = "name: Example\non: push\npermissions:\n  contents: read\n"
UNDECLARED = "name: Example\non: push\n"
SCRIPT_MODULE = "ci_workflow_configuration.check_workflow_permissions"


def build_directory(root: Path, workflows: dict[str, str]) -> Path:
    """Write each named fixture under ``root``."""
    for name, content in workflows.items():
        (root / name).write_text(content, encoding="utf-8")
    return root


def _run_permissions_cli(
    directory: Path, *arguments: str
) -> subprocess.CompletedProcess[str]:
    """Run the permission check with the supplied CLI arguments."""
    return subprocess.run(
        [sys.executable, "-m", SCRIPT_MODULE, str(directory), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_passes_for_declared_permissions(tmp_path: Path) -> None:
    directory = build_directory(tmp_path, {"ci.yml": DECLARED})

    result = _run_permissions_cli(directory)

    assert result.returncode == 0, result.stderr
    assert "declare permissions" in result.stdout
    assert result.stderr == ""


def test_cli_reports_undeclared_permissions(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"ci.yml": DECLARED, "release.yml": UNDECLARED}
    )

    result = _run_permissions_cli(directory)

    assert result.returncode == 1
    assert "release.yml declares no top-level" in result.stderr
    assert result.stdout == ""


def test_cli_accepts_an_exemption_for_a_workflow(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"ci.yml": DECLARED, "release.yml": UNDECLARED}
    )

    result = _run_permissions_cli(directory, "--exempt", "release.yml")

    assert result.returncode == 0, result.stderr
    assert "declare permissions" in result.stdout
    assert result.stderr == ""


def test_cli_rejects_an_exemption_for_a_non_workflow(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"ci.yml": DECLARED, "notes.md": "title: Notes\n"}
    )

    result = _run_permissions_cli(directory, "--exempt", "notes.md")

    assert result.returncode == 1
    assert "notes.md" in result.stderr
    assert "does not match a discovered workflow" in result.stderr
    assert result.stdout == ""


def test_the_search_finds_only_workflow_files(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"b.yml": DECLARED, "a.yml": DECLARED, "notes.md": ""}
    )
    (directory / "folder.yml").mkdir()
    assert workflow_files(directory) == [
        directory / "a.yml",
        directory / "b.yml",
    ]


def test_an_exempt_name_stops_binding_that_workflow(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"a.yml": DECLARED, "b.yml": UNDECLARED}
    )
    bound = workflows_bound_by_the_rule(workflow_files(directory), ("b.yml",))
    assert bound == [directory / "a.yml"]
    assert undeclared_permission_complaints(bound) == []


def test_a_workflow_without_a_block_names_itself(tmp_path: Path) -> None:
    directory = build_directory(tmp_path, {"a.yml": UNDECLARED})
    complaints = undeclared_permission_complaints(workflow_files(directory))
    assert len(complaints) == 1
    assert str(directory / "a.yml") in complaints[0]


def test_an_exemption_naming_a_missing_file_is_a_complaint(
    tmp_path: Path,
) -> None:
    """A renamed workflow makes the exemption obsolete."""
    directory = build_directory(tmp_path, {"a.yml": DECLARED})
    assert stale_exemption_complaints(workflow_files(directory), ("gone.yml",))


def test_an_exemption_on_a_declared_workflow_is_a_complaint(
    tmp_path: Path,
) -> None:
    """A declaration makes the exemption obsolete."""
    directory = build_directory(tmp_path, {"a.yml": DECLARED})
    assert stale_exemption_complaints(workflow_files(directory), ("a.yml",))


def test_an_exemption_that_still_applies_draws_no_complaint(
    tmp_path: Path,
) -> None:
    directory = build_directory(tmp_path, {"a.yml": UNDECLARED})
    assert (
        stale_exemption_complaints(workflow_files(directory), ("a.yml",)) == []
    )


def test_a_missing_directory_is_a_complaint_not_a_pass(tmp_path: Path) -> None:
    """A missing directory would otherwise appear to pass."""
    missing = tmp_path / "gone"
    assert discovery_complaints(missing, [], []) != []


def test_a_directory_binding_no_workflow_is_a_complaint(
    tmp_path: Path,
) -> None:
    directory = build_directory(tmp_path, {"notes.md": ""})
    assert discovery_complaints(directory, [], []) != []


def test_a_yaml_suffix_the_glob_misses_is_a_complaint(tmp_path: Path) -> None:
    """Report workflows outside the supported glob."""
    directory = build_directory(
        tmp_path, {"a.yml": DECLARED, "b.yaml": UNDECLARED}
    )
    bound = workflow_files(directory)
    assert discovery_complaints(directory, bound, [directory / "b.yaml"]) != []
    assert discovery_complaints(directory, bound, []) == []
