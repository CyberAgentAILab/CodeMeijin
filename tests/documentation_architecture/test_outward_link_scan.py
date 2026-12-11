"""Expected outward link targets for Markdown links and images."""

import pytest

from documentation_architecture.outward_link_scan import outward_link_targets

# ``docs/principles`` is the single source of truth: the derived layers
# read it, and derivative repositories receive a copy of it. A link is
# outward when its target names a location the directory does not own —
# the parent directory, the repository root, or this directory reached
# from outside. Such a target survives in this repository and vanishes
# in the copy. An image is outward on the same grounds as a document: a
# principle that cannot render without a file it does not own is not
# self-contained. Everything else names a location the directory owns,
# or one no layer here derives from.
LINK_SHAPES = [
    pytest.param(
        "[Function design](../python/function_design.md)",
        ["../python/function_design.md"],
        id="parent-directory",
    ),
    pytest.param(
        "[Contributing](/CONTRIBUTING.md)",
        ["/CONTRIBUTING.md"],
        id="repository-absolute",
    ),
    pytest.param(
        "[Data shapes](../principles/data_shapes.md)",
        ["../principles/data_shapes.md"],
        id="back-into-this-directory",
    ),
    pytest.param(
        "![Nesting](../assets/nesting.png)",
        ["../assets/nesting.png"],
        id="image-outside-the-directory",
    ),
    pytest.param(
        '<a href="../python/README.md">Python</a>',
        ["../python/README.md"],
        id="html-link-outside-the-directory",
    ),
    pytest.param(
        "<IMG SRC='../assets/nesting.png' alt='Nesting'>",
        ["../assets/nesting.png"],
        id="html-image-outside-the-directory",
    ),
    pytest.param(
        '[One](../one.md) <a href="./&#46;&#46;/two.md">Two</a> '
        '<img src="/three.png" />',
        ["../one.md", "./../two.md", "/three.png"],
        id="markdown-and-html-in-document-order",
    ),
    pytest.param(
        '<a id="section"></a> <a href="#section">Section</a> '
        '<img src="figure.png" alt="Figure">',
        [],
        id="html-anchors-and-image-inside-the-directory",
    ),
    pytest.param(
        '<a href="https://example.com">External</a> '
        '<!-- <img src="../unused.png"> -->',
        [],
        id="external-html-link-and-comment",
    ),
    pytest.param(
        'Write `<a href="../example.md">Example</a>`.\n\n'
        '```html\n<img src="../example.png">\n```',
        [],
        id="html-shown-as-code",
    ),
    pytest.param(
        "[Python](./../python/README.md?view=1#examples)",
        ["./../python/README.md?view=1#examples"],
        id="link-outside-after-dot-segment",
    ),
    pytest.param(
        "![Nesting](sub/../../assets/nesting.png)",
        ["sub/../../assets/nesting.png"],
        id="image-outside-after-cancelling-segments",
    ),
    pytest.param(
        "[Python](./%2e%2E/python/README.md)",
        ["./%2e%2E/python/README.md"],
        id="link-outside-after-encoded-parent-segment",
    ),
    pytest.param(
        "![Nesting](sub/.%2E/%2e./assets/nesting.png)",
        ["sub/.%2E/%2e./assets/nesting.png"],
        id="image-outside-after-mixed-parent-segments",
    ),
    pytest.param(
        "[Download](./..%2Fguide.md)",
        [],
        id="encoded-slash-does-not-make-parent-segment",
    ),
    pytest.param(
        "[Cognitive load](./cognitive_load.md)",
        [],
        id="explicit-sibling",
    ),
    pytest.param(
        "[Cognitive load](cognitive_load.md)",
        [],
        id="bare-sibling",
    ),
    pytest.param(
        "![Nesting](./nesting.png)",
        [],
        id="image-inside-the-directory",
    ),
    pytest.param(
        "[What each construct adds](#what-each-construct-adds)",
        [],
        id="heading-in-this-document",
    ),
    pytest.param(
        "[PEP 8](https://peps.python.org/pep-0008/)",
        [],
        id="external-url",
    ),
    pytest.param(
        "[Maintainer](mailto:maintainer@example.com)",
        [],
        id="mail-address",
    ),
    pytest.param(
        "[Function design]( ../python/function_design.md)",
        ["../python/function_design.md"],
        id="space-after-the-bracket",
    ),
    pytest.param(
        "[One](../python/README.md) and [two](/README.md)",
        ["../python/README.md", "/README.md"],
        id="two-links-in-one-document",
    ),
    pytest.param(
        "[Function design][design]\n\n[design]: ../python/function_design.md",
        ["../python/function_design.md"],
        id="reference-style-link",
    ),
    pytest.param(
        "Never write `[Function design](../python/function_design.md)`.",
        [],
        id="link-shown-in-a-code-span",
    ),
    pytest.param(
        "```\n[Function design](../python/function_design.md)\n```",
        [],
        id="link-shown-in-a-code-block",
    ),
    pytest.param(
        "A paragraph that names no link at all.",
        [],
        id="no-link",
    ),
]


@pytest.mark.parametrize("markdown, outward_targets", LINK_SHAPES)
def test_the_scan_reports_the_targets_that_leave_the_directory(
    markdown: str, outward_targets: list[str]
) -> None:
    assert outward_link_targets(markdown) == outward_targets


def test_the_table_rules_on_both_verdicts() -> None:
    """Fail when the rows stop covering one of the two answers.

    A table holding only outward shapes passes against a scan that
    reports every link, and one holding only inward shapes passes
    against a scan that reports none — the failure this file exists to
    catch. Both verdicts stay represented, so the table constrains the
    scan from both sides.
    """
    verdicts = [bool(shape.values[1]) for shape in LINK_SHAPES]
    assert any(verdicts)
    assert not all(verdicts)
