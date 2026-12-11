#!/usr/bin/env python3
"""Report links from principle documents to other directories.

Principles must be readable without the language guides and other
documents that derive from them. The check includes the directory
index so the principles can be copied on their own.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import tyro
from tyro.conf import Positional

from documentation_architecture.outward_link_scan import outward_link_targets

# The index must also work when the principles are copied on their own.
DIRECTORY_INDEX = "README.md"


@dataclass(frozen=True)
class PrinciplesLinkCheckSettings:
    """Check that documents link within their own directory."""

    directory: Positional[str]
    """Directory whose documents everything else derives from."""


def principle_documents(directory: Path) -> list[Path]:
    """Find Markdown documents recursively in sorted order."""
    return sorted(directory.glob("**/*.md"))


def outward_link_complaints(
    documents: list[Path], directory: Path
) -> list[str]:
    """Report documents that link outside the directory."""
    complaints: list[str] = []
    for document in documents:
        document_directory = document.parent.relative_to(directory)
        targets = outward_link_targets(
            document.read_text(encoding="utf-8"),
            PurePosixPath(document_directory.as_posix()),
        )
        if targets:
            complaints.append(
                f"{document} links to {targets}, outside {directory}. "
                f"Everything else in the repository derives from this "
                f"directory, so a link out of it inverts that dependency: "
                f"state what the principle asserts in the document's own "
                f"vocabulary, and let the derived document link back here."
            )
    return complaints


def discovery_complaints(directory: Path, documents: list[Path]) -> list[str]:
    """Return why the discovery cannot be trusted, empty when it can.

    A run must check at least one document before it can pass.
    """
    if not directory.is_dir():
        return [f"{directory} is not a directory, so no document was checked."]
    if not documents:
        return [
            f"{directory} holds no Markdown document, so nothing was checked."
        ]
    if directory / DIRECTORY_INDEX not in documents:
        return [
            f"{directory / DIRECTORY_INDEX} is missing from the documents "
            f"found, so the rule is not binding the directory index."
        ]
    return []


def _exit_with(complaint: str) -> None:
    """Print a complaint and exit with status 1."""
    print(complaint, file=sys.stderr)
    sys.exit(1)


def main() -> None:
    """Check the requested directory and exit 1 on a violation."""
    settings = tyro.cli(PrinciplesLinkCheckSettings)
    directory = Path(settings.directory)
    documents = principle_documents(directory)
    complaints = discovery_complaints(
        directory, documents
    ) + outward_link_complaints(documents, directory)
    if complaints:
        _exit_with("\n".join(complaints))
    print(f"{len(documents)} documents in {directory} link only inside it.")


if __name__ == "__main__":
    main()
