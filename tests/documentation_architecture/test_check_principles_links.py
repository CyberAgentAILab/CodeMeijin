"""Exercise outward-link checks against temporary directories."""

import subprocess
import sys
from pathlib import Path

from documentation_architecture.check_principles_links import (
    DIRECTORY_INDEX,
    discovery_complaints,
    outward_link_complaints,
    principle_documents,
)

SCRIPT_MODULE = "documentation_architecture.check_principles_links"


def build_directory(root: Path, documents: dict[str, str]) -> Path:
    """Write each named fixture under ``root``."""
    for name, content in documents.items():
        document = root / name
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text(content, encoding="utf-8")
    return root


def _run_principles_cli(directory: Path) -> subprocess.CompletedProcess[str]:
    """Run the link check against the supplied directory."""
    return subprocess.run(
        [sys.executable, "-m", SCRIPT_MODULE, str(directory)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_passes_for_links_inside_the_directory(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"README.md": "[a](./a.md)", "a.md": "# A"}
    )

    result = _run_principles_cli(directory)

    assert result.returncode == 0, result.stderr
    assert "link only inside" in result.stdout
    assert result.stderr == ""


def test_cli_reports_a_link_outside_the_directory(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path, {"README.md": "", "a.md": "[x](../python/x.md)"}
    )

    result = _run_principles_cli(directory)

    assert result.returncode == 1
    assert "a.md links to" in result.stderr
    assert "../python/x.md" in result.stderr
    assert result.stdout == ""


def test_the_search_finds_documents_below_the_directory_too(
    tmp_path: Path,
) -> None:
    """The rule also covers principles in subdirectories."""
    directory = build_directory(
        tmp_path,
        {DIRECTORY_INDEX: "", "a.md": "", "nested/b.md": "", "c.txt": ""},
    )
    found = principle_documents(directory)
    assert found == [
        directory / DIRECTORY_INDEX,
        directory / "a.md",
        directory / "nested" / "b.md",
    ]


def test_a_clean_directory_draws_no_complaint(tmp_path: Path) -> None:
    directory = build_directory(
        tmp_path,
        {DIRECTORY_INDEX: "[a](./a.md)", "a.md": "[PEP 8](https://x/)"},
    )
    documents = principle_documents(directory)
    assert discovery_complaints(directory, documents) == []
    assert outward_link_complaints(documents, directory) == []


def test_nested_links_resolve_from_the_document_directory(
    tmp_path: Path,
) -> None:
    """Keep links inside the scan root and report links above it."""
    directory = build_directory(
        tmp_path,
        {
            DIRECTORY_INDEX: "",
            "nested/a.md": (
                "[Index](./../README.md) [Outside](./../../python/x.md)"
            ),
        },
    )
    complaints = outward_link_complaints(
        principle_documents(directory), directory
    )
    assert len(complaints) == 1
    assert "./../../python/x.md" in complaints[0]
    assert "./../README.md" not in complaints[0]


def test_an_outward_link_names_the_document_and_the_target(
    tmp_path: Path,
) -> None:
    directory = build_directory(
        tmp_path, {DIRECTORY_INDEX: "", "a.md": "[x](../python/x.md)"}
    )
    complaints = outward_link_complaints(
        principle_documents(directory), directory
    )
    assert len(complaints) == 1
    assert str(directory / "a.md") in complaints[0]
    assert "../python/x.md" in complaints[0]


def test_a_missing_directory_is_a_complaint_not_a_pass(tmp_path: Path) -> None:
    """A missing directory would otherwise appear to pass."""
    missing = tmp_path / "gone"
    assert discovery_complaints(missing, principle_documents(missing)) != []


def test_a_directory_holding_no_markdown_is_a_complaint(
    tmp_path: Path,
) -> None:
    directory = build_directory(tmp_path, {"notes.txt": ""})
    assert (
        discovery_complaints(directory, principle_documents(directory)) != []
    )


def test_a_directory_without_its_index_is_a_complaint(tmp_path: Path) -> None:
    """The rule covers the directory index."""
    directory = build_directory(tmp_path, {"a.md": ""})
    assert (
        discovery_complaints(directory, principle_documents(directory)) != []
    )
