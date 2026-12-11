"""Which fix sentences render with a link, and the check that rejects
them."""

from __future__ import annotations

import pytest

from python_quality_analysis.rule_registry import general_layer_of
from rule_documents.fix_links import (
    may_render_a_link,
    reject_a_fix_rendering_a_link,
)

# The GitHub Flavored Markdown spec decides each verdict, not the
# renderer under test: its links, raw HTML, autolinks and autolink
# extension (bare www, URL and email) link; a reference link with no
# definition and a code span stay literal text.
LINKED = [
    "Split it, as [T14](catalog.md) shows.",
    'Split it, as <a href="catalog.md">T14</a> shows.',
    'Split it, as <A HREF="catalog.md">T14</A> shows.',
    "Split it, as <https://example.com> shows.",
    "Split it, or ask <maintainers@example.com>.",
    "Split it, as https://example.com shows.",
    "Split it, as www.example.com shows.",
    "Split it, or ask maintainers@example.com.",
]
# GitHub renders this raw HTML as no link, but the check rejects all
# raw HTML: cmark-gfm's safe output drops it, so an anchor and any other
# tag look the same.
RAW_HTML = [
    "Split it<br>now.",
    "Split it <!-- or not --> now.",
]
UNLINKED = [
    "Split the function by responsibility.",
    "Split it, as [T14][catalog] shows.",
    "Use a list [like this], or keep a < b.",
    "Use `@dataclass`, `[T14](catalog.md)` or `www.example.com`.",
    "Flatten the hierarchy to at most {depth_limit} levels.",
]


@pytest.mark.parametrize("sentence", LINKED)
def test_a_sentence_github_links_renders_a_link(sentence: str) -> None:
    assert may_render_a_link(sentence)


@pytest.mark.parametrize("sentence", RAW_HTML)
def test_a_sentence_holding_raw_html_may_render_a_link(sentence: str) -> None:
    assert may_render_a_link(sentence)


@pytest.mark.parametrize("sentence", UNLINKED)
def test_a_sentence_github_leaves_as_text_renders_none(sentence: str) -> None:
    assert not may_render_a_link(sentence)


def test_a_fix_rendering_a_link_is_rejected_naming_the_smell() -> None:
    general = general_layer_of(
        {
            "smells": {
                "SMELL-C4": {
                    "status": "active",
                    "name": "Deep Call Chain",
                    "severity": "CRITICAL",
                    "rule": "A call chain reaches work through calls that"
                    " add no value.",
                    "fix": "Flatten the chain, as www.example.com shows.",
                    "fix_ref": ["T4"],
                }
            },
            "transformations": {
                "T4": {"name": "Flatten", "trigger": "Chains."}
            },
        }
    )
    with pytest.raises(ValueError, match="a.json: SMELL-C4's fix renders"):
        reject_a_fix_rendering_a_link(general, "a.json")
