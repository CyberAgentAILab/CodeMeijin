"""The scan that finds a registry threshold written out in prose.

This module decides questions about strings. It opens no file, and it
knows nothing about which documents must be clean.

``test_threshold_copies.py`` asserts that no hand-written page under
``docs/`` states a number a language file in ``rules/`` holds, and an
empty result is what a clean repository produces. A scan that matches
nothing produces the same empty result, so the same file also runs the
scan on input of its own.
"""

import itertools
import re
from typing import NamedTuple
from xml.etree import ElementTree

from markdown_structure.rendered_tree import (
    is_block,
    rendered_tree,
    source_lines,
    visible_text,
)

# A rule sentence reads a parameter as "{name} statements" or as
# "{name} or more levels", so the noun after the placeholder names what
# the number counts.
_UNIT_AFTER_PLACEHOLDER = r"\{{{name}\}}(?: or more)? (\w+)"
# The blocks whose text a reader reads as prose. A code block is not
# one of them, so its text is never scanned.
_PROSE_TAGS = ("p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "th", "td")
# Prose says "steps" where a rule sentence says "statements", and
# "arguments" where it says "parameters".
UNIT_SYNONYMS = {"statements": ("steps",), "parameters": ("arguments",)}


class Limit(NamedTuple):
    """One threshold value and the nouns that name what it counts."""

    value: int
    units: tuple[str, ...]


class ProseBlock(NamedTuple):
    """The text a reader sees in one block, and the line it starts on.

    A soft line break stays in ``text`` as a newline, so the number of
    newlines before a place in it counts source lines from
    ``first_line``.
    """

    first_line: int
    text: str


class ThresholdQuote(NamedTuple):
    """A place in prose that writes a threshold out, as a reader
    reads it."""

    line: int
    excerpt: str


def limit_unit(rule_sentence: str, parameter_name: str) -> str:
    """Return the noun ``rule_sentence`` counts its parameter in.

    Example:
        >>> limit_unit("more than {limit} statements.", "limit")
        'statements'
    """
    pattern = _UNIT_AFTER_PLACEHOLDER.format(name=re.escape(parameter_name))
    match = re.search(pattern, rule_sentence)
    if match is None:
        raise ValueError(
            f"no noun follows {parameter_name} in {rule_sentence}"
        )
    return match.group(1)


def unit_nouns(unit: str) -> tuple[str, ...]:
    """Return ``unit`` and the other nouns prose uses for it.

    Example:
        >>> unit_nouns("parameters")
        ('parameters', 'arguments')
    """
    return (unit, *UNIT_SYNONYMS.get(unit, ()))


def quote_pattern(limit: Limit) -> re.Pattern[str]:
    """Return the pattern of ``limit``'s value written before its unit.

    The value may carry "+" or "or more", and a hyphen may join it to
    the singular unit, as in "10-statement functions". A heading or the
    start of a sentence capitalizes the unit, and the copy goes stale
    all the same, so case does not matter.

    Example:
        >>> pattern = quote_pattern(Limit(10, ("statements",)))
        >>> texts = ("≤10-statement", "110 statements")
        >>> [bool(pattern.search(text)) for text in texts]
        [True, False]
    """
    singulars = "|".join(
        re.escape(unit.removesuffix("s")) for unit in limit.units
    )
    return re.compile(
        rf"(?<![\w.]){limit.value}(?:\+|\s+or\s+more)?[\s-]+"
        rf"(?:{singulars})s?\b",
        re.IGNORECASE,
    )


def prose_blocks(markdown: str) -> list[ProseBlock]:
    """Return the text of every prose block ``markdown`` renders to.

    A reader reads the rendered page, not its source. Emphasis, links
    and code spans change how a copy looks, not what it says, a soft
    line break joins two source lines into one sentence, and a fence
    may hold a shorter fence. Reading what cmark-gfm renders covers all
    of these at once.

    Example:
        >>> page = "≤10 **steps**, see\\n[here](a.md)\\n\\n    x"
        >>> prose_blocks(page)
        [ProseBlock(first_line=1, text='≤10 steps, see\\nhere')]
    """
    return [
        ProseBlock(source_lines(block).start, own_text(block))
        for block in rendered_tree(markdown).iter()
        if block.tag in _PROSE_TAGS
    ]


def own_text(block: ElementTree.Element) -> str:
    """Return the text a block shows before the first block nested in
    it.

    A list item that holds a paragraph or a nested list shows that text
    as a block of its own, so it is not read twice.

    Example:
        >>> item = rendered_tree("- a *b*\\n  - c").find("ul/li")
        >>> own_text(item)
        'a b'
    """
    inline = itertools.takewhile(lambda child: not is_block(child), block)
    pieces = [
        block.text or "",
        *(visible_text(child) + (child.tail or "") for child in inline),
    ]
    return "".join(pieces).strip()


def threshold_quotes(
    blocks: list[ProseBlock], limits: list[Limit]
) -> list[ThresholdQuote]:
    """Return every place in ``blocks`` that writes a limit's value
    before its unit, with the source line it starts on.

    The excerpt joins a wrapped copy onto one line, so a copy reads the
    same however its paragraph is wrapped.

    Example:
        >>> limits = [Limit(5, ("parameters", "arguments"))]
        >>> blocks = [ProseBlock(3, "Takes ≤5\\narguments.")]
        >>> threshold_quotes(blocks, limits)
        [ThresholdQuote(line=3, excerpt='5 arguments')]
    """
    patterns = [quote_pattern(limit) for limit in limits]
    return [
        ThresholdQuote(
            block.first_line + block.text[: match.start()].count("\n"),
            " ".join(match.group().split()),
        )
        for block in blocks
        for pattern in patterns
        for match in pattern.finditer(block.text)
    ]
