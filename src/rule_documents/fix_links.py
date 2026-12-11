"""Reject a fix sentence that renders with a link of its own.

The renderings of a fix sit in different directories, so a relative link
that resolves from one of them points at no file from another. Each
rendering links the transformations ``fix_ref`` names, with a path it
computes, so the fix sentence itself must render with no link at all.

Markdown has more link forms than a pattern can list, so the check asks
a renderer instead. GitHub renders with cmark-gfm, whose autolink
extension also links a bare URL or email address that Zensical leaves as
text: a sentence GitHub renders without a link renders without one in
Zensical too.

Raw HTML is rejected as well, link or not. GitHub renders an HTML anchor
as a link, and the element tree holds raw HTML only as the comment
cmark-gfm leaves in its place, so the check cannot tell an anchor from
any other tag."""

from __future__ import annotations

from markdown_structure.rendered_tree import has_raw_html, rendered_tree
from python_quality_analysis.language_derivation import active_smells_of
from python_quality_analysis.rule_registry import GeneralLayer

LINK_TAG = "a"


def may_render_a_link(sentence: str) -> bool:
    """Return whether GitHub renders the sentence with a link in it, or
    may, because it holds raw HTML.

    Example:
        >>> may_render_a_link("Split it, as www.example.com shows.")
        True
        >>> may_render_a_link("Split it<br>now.")
        True
        >>> may_render_a_link("Use `@dataclass` or a list [like this].")
        False
    """
    tree = rendered_tree(sentence)
    return tree.find(f".//{LINK_TAG}") is not None or has_raw_html(tree)


def reject_a_fix_rendering_a_link(general: GeneralLayer, source: str) -> None:
    """Reject a fix sentence that renders with a link, naming the
    source.

    Example:
        >>> from python_quality_analysis.rule_registry import (
        ...     general_layer_of,
        ... )
        >>> general = general_layer_of(
        ...     {"smells": {}, "transformations": {}}
        ... )
        >>> reject_a_fix_rendering_a_link(general, "a.json")
    """
    linked = [
        smell_id
        for smell_id, entry in active_smells_of(general).items()
        if may_render_a_link(entry.fix)
    ]
    if linked:
        raise ValueError(
            f"{source}: {linked[0]}'s fix renders with a link; each"
            " rendering links the transformations fix_ref names"
        )
