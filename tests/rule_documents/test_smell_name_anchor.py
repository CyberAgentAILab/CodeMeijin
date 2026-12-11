"""What an accepted smell name must give its heading: one anchor that
every link built from the name reaches.

The oracles are independent of the name check: Zensical's slug function,
GitHub's renderer for the heading text, and the normative schema for the
verdict.
"""

from __future__ import annotations

from collections.abc import Callable

import cmarkgfm
from hypothesis import given, settings
from hypothesis import strategies as st
from markdown.extensions.toc import slugify as site_slugify

from python_quality_analysis import rule_registry as package_loader
from rule_documents.rule_rendering import heading_anchor
from spec import rule_registry as schema

# About one drawn name in ten is accepted, and only those reach the
# anchor and rendering laws, so more examples are drawn than elsewhere.
PROPERTY_SETTINGS = settings(derandomize=True, max_examples=2000)
REJECTIONS = (package_loader.RegistryRejection, schema.RegistryRejection)

# A word of only ( ) / vanishes from an anchor, a space or "-" beside
# another one is where GitHub and Zensical disagree, and a Markdown word
# renders as other text, so names are built from these parts far more
# often than uniform text would build them.
MARKDOWN_WORD = st.sampled_from(
    ["#", "*a*", "a_b_", "[a](b)", "<b>a</b>", "&amp;", "`a`", "\\*"]
)
WORD = st.text(alphabet="Aa0()/", min_size=1, max_size=4) | MARKDOWN_WORD
SEPARATOR = st.sampled_from(["", " ", "-", " - ", " / ", " ( ", "  ", "--"])


def joined_name(first: str, rest: list[tuple[str, str]]) -> str:
    """The name the words and the separators before them spell."""
    return first + "".join(separator + word for separator, word in rest)


NAME_CANDIDATE = st.builds(
    joined_name, WORD, st.lists(st.tuples(SEPARATOR, WORD), max_size=3)
)


def is_accepted(name: str) -> bool:
    """Whether the shipped loader accepts ``name`` as a smell name."""
    try:
        package_loader.smell_name_of(name)
    except package_loader.RegistryRejection:
        return False
    return True


def verdict(validator: Callable[[str], str], name: str) -> str:
    """What one validator says about ``name``, as text to compare."""
    try:
        return f"accepted {validator(name)}"
    except REJECTIONS as rejection:
        return f"rejected {rejection}"


@PROPERTY_SETTINGS
@given(NAME_CANDIDATE)
def test_an_accepted_name_gets_one_anchor_on_github_and_zensical(
    name: str,
) -> None:
    heading = f"SMELL-H1: {name}"
    assert not is_accepted(name) or (
        heading_anchor(heading) == site_slugify(heading, "-")
    )


@PROPERTY_SETTINGS
@given(NAME_CANDIDATE)
def test_an_accepted_name_renders_as_itself(name: str) -> None:
    # The anchor is built from the raw name, so the heading must show
    # exactly that text and nothing Markdown turned it into.
    html = cmarkgfm.github_flavored_markdown_to_html(f"### SMELL-H1: {name}\n")
    assert not is_accepted(name) or html == f"<h3>SMELL-H1: {name}</h3>\n"


@PROPERTY_SETTINGS
@given(NAME_CANDIDATE | st.text(max_size=12))
def test_the_loader_judges_a_name_as_the_schema_does(name: str) -> None:
    # One field holds the only defect, so the message is compared too.
    assert verdict(package_loader.smell_name_of, name) == verdict(
        schema.smell_name_of, name
    )
