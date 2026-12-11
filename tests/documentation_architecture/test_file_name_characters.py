"""Test that every tracked path uses only characters every tool reads
the same way.

A Markdown link, a URL and a shell command must all name the same file.
``(`` and ``)`` end a Markdown link early, ``'`` and a space need quotes
in a shell and percent-encoding in a URL, and GitHub Flavored Markdown
drops a trailing ``.`` or ``_`` from a bare URL. The scans in this
directory, such as ``own_repository_link_scan.py``, rely on this rule
instead of parsing each of those contexts.
"""

import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

# A segment ends in neither ``.`` nor ``_``: GitHub Flavored Markdown
# drops both from the end of a bare URL. The other characters it drops
# there are outside the set already.
_PATH_SEGMENT = r"[A-Za-z0-9._-]*[A-Za-z0-9-]"
_SAFE_PATH = re.compile(rf"{_PATH_SEGMENT}(?:/{_PATH_SEGMENT})*")


def is_safe_path(path: str) -> bool:
    """Return whether ``path`` follows the file-name rule.

    Example:
        >>> is_safe_path("docs/guide(v2).md")
        False
    """
    return _SAFE_PATH.fullmatch(path) is not None


def tracked_paths() -> list[str]:
    # ``-z`` keeps each path as is; without it git quotes a path that
    # holds an unusual character, and the quotes would hide the defect.
    # ``surrogateescape`` keeps a byte that is not UTF-8 instead of
    # raising ``UnicodeDecodeError``, so the failure message names that
    # path too.
    listing = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        errors="surrogateescape",
        check=True,
    ).stdout
    return [path for path in listing.split("\0") if path]


@pytest.mark.parametrize(
    "path",
    [
        "docs/guide(v2).md",
        "docs/what's-new.md",
        "docs/release notes.md",
        "docs/draft_/notes.md",
        "docs/notes.",
        "docs/ガイド.md",
    ],
)
def test_rule_rejects_unsafe_path(path: str) -> None:
    assert not is_safe_path(path)


@pytest.mark.parametrize(
    "path",
    [
        "docs/guide-v2.md",
        "docs/whats-new.md",
        ".github/workflows/pytest.yml",
        "tests/documentation_architecture/__init__.py",
    ],
)
def test_rule_accepts_safe_path(path: str) -> None:
    assert is_safe_path(path)


def test_every_tracked_path_uses_safe_characters() -> None:
    paths = tracked_paths()
    assert "README.md" in paths, "git ls-files did not list the root README"
    unsafe_paths = [path for path in paths if not is_safe_path(path)]
    assert not unsafe_paths, (
        f"{unsafe_paths} use characters outside A-Z, a-z, 0-9, '.', '_', "
        f"'-' and '/', or a part of the path ends in '.' or '_'. Rename "
        f"each file so a Markdown link, a URL and a shell command read its "
        f"path the same way."
    )
