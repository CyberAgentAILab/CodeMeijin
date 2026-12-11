"""Test that every URL into this repository at ``main`` names a path the
checkout holds.

A document links to a repository file outside ``docs/`` with an absolute
URL. lychee passes such a URL whether or not the path exists, because
for this internal repository it confirms only that the repository
exists. The pull request that renames or deletes the target therefore
passes, and the link breaks unnoticed. Resolving the path in the
checkout fails that pull request instead.

This file judges the repository, and the scan is its instrument. Whether
the instrument is correct is decided in
``test_own_repository_link_scan.py``: an empty result here means every
link resolves only while the scan still matches.
"""

from pathlib import Path

import pytest
from own_repository_link_scan import own_repository_link_paths

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIRECTORY = REPO_ROOT / "docs"
ROOT_DOCUMENTS = [
    REPO_ROOT / "README.md",
    *REPO_ROOT.glob("CONTRIBUTING.md"),
]
DOCUMENTS = sorted(DOCS_DIRECTORY.glob("**/*.md")) + ROOT_DOCUMENTS


@pytest.mark.parametrize(
    "document",
    DOCUMENTS,
    ids=lambda document: str(document.relative_to(REPO_ROOT)),
)
def test_every_own_repository_link_resolves_in_the_checkout(
    document: Path,
) -> None:
    paths = own_repository_link_paths(document.read_text(encoding="utf-8"))
    missing_paths = [path for path in paths if not (REPO_ROOT / path).exists()]
    assert not missing_paths, (
        f"{document.relative_to(REPO_ROOT)} links at main to "
        f"{missing_paths}, which the checkout does not hold. After this "
        f"change merges, these links point at nothing. Link to the path "
        f"the file has now."
    )


def test_the_check_reads_the_documents_that_hold_such_links() -> None:
    """Guard against the document list missing what it must cover.

    The assertion above is parametrized over ``DOCUMENTS``: if ``docs/``
    moves, the parametrization empties out and the suite goes green
    while checking nothing. ``docs/git/workflow.md`` links to the source
    of the commit types, the link this check was written for.
    """
    assert DOCS_DIRECTORY / "git" / "workflow.md" in DOCUMENTS
    assert all(document.is_file() for document in ROOT_DOCUMENTS)
