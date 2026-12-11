"""Decision table pinning which URLs the own-repository link scan
reports, and the path it reports for each.

This file judges the scan, never a real document. Whether the
repository's links resolve is decided in
``test_own_repository_links_resolve.py``.

That file asserts every path the scan reports exists in the checkout.
A scan that matches nothing reports no path, and the assertion there
reads that as every link resolving. These rows tell the two apart: each
states which path a URL names in this repository's checkout, and the
pattern is what has to agree.
"""

import pytest
from own_repository_link_scan import own_repository_link_paths

REPOSITORY_URL = "https://github.com/CyberAgentAILab/CodeMeijin"

# A URL names a path in the checkout when it points into this repository
# at ``main``, the ref every pull request is merged into. The path is
# what the checkout must hold, decoded from its percent-encoded form; a
# heading fragment or a query string selects inside the file and is not
# part of the path. A URL at another
# ref names a snapshot the checkout does not hold, and a URL into
# another repository names nothing here.
URL_SHAPES = [
    pytest.param(
        f"[config]({REPOSITORY_URL}/blob/main/release-please-config.json)",
        ["release-please-config.json"],
        id="file-link",
    ),
    pytest.param(
        f"[workflows]({REPOSITORY_URL}/tree/main/.github/workflows)",
        [".github/workflows"],
        id="directory-link",
    ),
    pytest.param(
        f"[hook]({REPOSITORY_URL}/blob/main/src/README.md#automatic-checks)",
        ["src/README.md"],
        id="heading-fragment",
    ),
    pytest.param(
        f"[plain]({REPOSITORY_URL}/blob/main/README.md?plain=1)",
        ["README.md"],
        id="query-string",
    ),
    pytest.param(
        f"[notes]({REPOSITORY_URL}/blob/main/docs/release%20notes.md)",
        ["docs/release notes.md"],
        id="percent-encoded-path",
    ),
    pytest.param(
        f"<{REPOSITORY_URL}/blob/main/LICENSE>",
        ["LICENSE"],
        id="autolink",
    ),
    pytest.param(
        f"See {REPOSITORY_URL}/blob/main/CHANGELOG.md for the history.",
        ["CHANGELOG.md"],
        id="bare-url-in-prose",
    ),
    pytest.param(
        f"The history is at {REPOSITORY_URL}/blob/main/CHANGELOG.md.",
        ["CHANGELOG.md"],
        id="bare-url-ending-a-sentence",
    ),
    pytest.param(
        f"See {REPOSITORY_URL}/tree/main/docs/git, then the workflow.",
        ["docs/git"],
        id="bare-url-before-a-comma",
    ),
    pytest.param(
        f"[One]({REPOSITORY_URL}/blob/main/a.md) and "
        f"[two]({REPOSITORY_URL}/blob/main/b.md)",
        ["a.md", "b.md"],
        id="two-links-in-one-document",
    ),
    pytest.param(
        f"[tag]({REPOSITORY_URL}/blob/v1.0.0/release-please-config.json)",
        [],
        id="other-ref",
    ),
    pytest.param(
        "[other](https://github.com/CyberAgentAILab/OtherRepository/blob/main/x.md)",
        [],
        id="other-repository",
    ),
    pytest.param(
        f"[repository]({REPOSITORY_URL})",
        [],
        id="repository-root",
    ),
    pytest.param(
        "[Function design](../python/function_design.md)",
        [],
        id="relative-link",
    ),
]


@pytest.mark.parametrize("markdown, paths", URL_SHAPES)
def test_the_scan_reports_the_checkout_path_each_url_names(
    markdown: str, paths: list[str]
) -> None:
    assert own_repository_link_paths(markdown) == paths


def test_the_table_rules_on_both_verdicts() -> None:
    """Fail when the rows stop covering one of the two answers.

    A table holding only reported shapes passes against a scan that
    reports every URL, and one holding only ignored shapes passes
    against a scan that reports none. Both verdicts stay represented, so
    the table constrains the pattern from both sides.
    """
    verdicts = [bool(shape.values[1]) for shape in URL_SHAPES]
    assert any(verdicts)
    assert not all(verdicts)
