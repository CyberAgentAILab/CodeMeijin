"""One rule rendered as Markdown: its sentences, its links and its row.

Every function here takes records and returns text, and reads no file. A
document places a rendering in a directory of its own, so each function
that writes a link takes the path from that directory to its target.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import NamedTuple

from python_quality_analysis.language_derivation import (
    DerivedRule,
    Enforcement,
)
from python_quality_analysis.rule_registry import (
    LINE_BREAK_PATTERN,
    PLACEHOLDER_PATTERN,
    SEVERITY_LETTER_POSITION,
    ActiveSmell,
    Severity,
    SmellId,
    Transformation,
    TransformationId,
)
from python_quality_analysis.transformation_pages import (
    transformation_heading,
    transformation_page_name,
)

SEVERITY_ORDER: tuple[Severity, ...] = ("CRITICAL", "HIGH", "MEDIUM")
SEVERITY_HEADINGS: Mapping[Severity, str] = {
    "CRITICAL": "CRITICAL — Never commit; fix immediately",
    "HIGH": "HIGH — Fix before merging",
    "MEDIUM": "MEDIUM — Fix when touching the file",
}
REPORTER_CLAUSES: Mapping[Enforcement, str] = {
    "checker": "and the checker reports it",
    "reviewer": "and a reviewer checks it",
}
SMELL_NUMBER_PATTERN = re.compile(r"[0-9]+")
# GitHub and Zensical drop every character a slug cannot hold.
UNSLUGGABLE_PATTERN = re.compile(r"[^\w\- ]")


class TableRow(NamedTuple):
    """One row of a rule table, every cell already rendered."""

    smell_id: SmellId
    severity: Severity
    cells: tuple[str, ...]


def heading_anchor(heading: str) -> str:
    """Return the anchor GitHub and Zensical give a heading.

    Example:
        >>> heading_anchor("SMELL-M6: What/How Comment")
        'smell-m6-whathow-comment'
    """
    slug = UNSLUGGABLE_PATTERN.sub("", heading.strip().lower())
    return slug.replace(" ", "-")


def short_id(smell_id: SmellId) -> str:
    """Return the ID without its ``SMELL-`` prefix, as a table shows it.

    Example:
        >>> short_id(SmellId("SMELL-H10"))
        'H10'
    """
    return smell_id[SEVERITY_LETTER_POSITION:]


def row_order(row: TableRow) -> tuple[int, int]:
    """Return the key that lists rows by severity, then by ID number.

    Comparing IDs as text would list ``H10`` before ``H2``.

    Example:
        >>> row_order(TableRow(SmellId("SMELL-H10"), "HIGH", ()))
        (1, 10)
    """
    number = SMELL_NUMBER_PATTERN.search(row.smell_id)
    assert number is not None
    return SEVERITY_ORDER.index(row.severity), int(number.group())


def neutral_sentence(sentence: str) -> str:
    """Return a sentence with each placeholder shown as its parameter
    name.

    A document that names no language shows the name, in a code span,
    where a language's document shows that language's number.

    Example:
        >>> neutral_sentence("A function takes more than {limit}.")
        'A function takes more than `limit`.'
    """
    return PLACEHOLDER_PATTERN.sub(
        lambda placeholder: f"`{placeholder.group(1)}`", sentence
    )


def table_cell(text: str) -> str:
    """Return text safe inside one Markdown table cell.

    A line break ends a table row, so each one becomes a space: the
    space a paragraph renders a soft line break as, which keeps the
    cell reading as the same sentence does in prose.

    Example:
        >>> table_cell("a | b")
        'a \\\\| b'
        >>> table_cell("one\\r\\ntwo")
        'one two'
    """
    return LINE_BREAK_PATTERN.sub(" ", text).replace("|", "\\|")


def transformation_link(transformation: Transformation, directory: str) -> str:
    """Return a link to one transformation's page.

    Example:
        >>> transformation_link(
        ...     Transformation(
        ...         TransformationId("T3"), "Deep Nesting", ""
        ...     ),
        ...     "../transformations/",
        ... )
        '[T3: Deep Nesting](../transformations/T3.md)'
    """
    heading = transformation_heading(transformation)
    page = transformation_page_name(transformation.transformation_id)
    return f"[{heading}]({directory}{page})"


def short_transformation_link(
    transformation_id: TransformationId, directory: str
) -> str:
    """Return the ID alone, linked to the transformation's page.

    Example:
        >>> short_transformation_link(
        ...     TransformationId("T3"), "../transformations/"
        ... )
        '[T3](../transformations/T3.md)'
    """
    page = transformation_page_name(transformation_id)
    return f"[{transformation_id}]({directory}{page})"


def fix_text(
    fix: str,
    fix_ref: Sequence[TransformationId],
    transformations: Mapping[TransformationId, Transformation],
    directory: str,
) -> str:
    """Return the fix sentence followed by a link to each
    transformation's page.

    The links follow the sentence as `` See <link>.``, joined by
    `` or `` when ``fix_ref`` names more than one transformation. Each
    link shows the transformation's heading, not its ID alone. This
    function adds every link, so the sentence itself holds none.

    Args:
        fix: The ``fix`` sentence of one smell, already rendered.
        fix_ref: The IDs of the transformations to link, in order.
        transformations: Every transformation, keyed by its ID.
        directory: The path from the rendered document to the
            transformation pages, put before each page name. Each
            document lives in its own directory, so each caller passes
            its own path.

    Returns:
        The sentence alone when ``fix_ref`` is empty, and the sentence
        with its links otherwise.

    Raises:
        KeyError: If an ID in ``fix_ref`` is missing from
            ``transformations``.

    Examples:
        >>> fix_text("Split it.", [], {}, "../transformations/")
        'Split it.'
        >>> split = Transformation(
        ...     TransformationId("T1"),
        ...     "Long Function Decomposition",
        ...     "",
        ... )
        >>> by_id = {split.transformation_id: split}
        >>> print(  # doctest: +NORMALIZE_WHITESPACE
        ...     fix_text(
        ...         "Split it.", [TransformationId("T1")], by_id,
        ...         "../transformations/",
        ...     )
        ... )
        Split it. See [T1: Long Function
        Decomposition](../transformations/T1.md).
        >>> nesting = Transformation(
        ...     TransformationId("T3"), "Deep Nesting Flattening", ""
        ... )
        >>> by_id[nesting.transformation_id] = nesting
        >>> print(  # doctest: +NORMALIZE_WHITESPACE
        ...     fix_text(
        ...         "Split it.",
        ...         [TransformationId("T1"), TransformationId("T3")],
        ...         by_id,
        ...         "../transformations/",
        ...     )
        ... )
        Split it. See [T1: Long Function
        Decomposition](../transformations/T1.md) or [T3: Deep Nesting
        Flattening](../transformations/T3.md).
    """
    links = [
        transformation_link(transformations[named], directory)
        for named in fix_ref
    ]
    if not links:
        return fix
    return f"{fix} See {' or '.join(links)}."


def smell_page_name(smell_id: SmellId) -> str:
    """Return the file name of one smell's page.

    The file name is the ID alone, so a renamed smell keeps its path.

    Example:
        >>> smell_page_name(SmellId("SMELL-H1"))
        'SMELL-H1.md'
    """
    return f"{smell_id}.md"


def smell_link(smell_id: SmellId, directory: str) -> str:
    """Return the short ID, linked to the smell's page.

    Example:
        >>> smell_link(SmellId("SMELL-H1"), "../smells/")
        '[H1](../smells/SMELL-H1.md)'
    """
    return f"[{short_id(smell_id)}]({directory}{smell_page_name(smell_id)})"


def language_document_links(language_names: Sequence[str]) -> str:
    """Return a link to each language's rules document, beside this one.

    Example:
        >>> language_document_links(["python", "typescript"])
        '[python.md](python.md), [typescript.md](typescript.md)'
    """
    return ", ".join(f"[{name}.md]({name}.md)" for name in language_names)


def neutral_trigger(
    entry: ActiveSmell,
    adopters: Sequence[str],
    every_language: Sequence[str],
) -> str:
    """Return the rule as the shared checklist states it.

    A measured rule names its parameter instead of a number, so the cell
    says which documents hold the numbers. A rule some languages leave
    out names the documents of the ones that adopt it, because every
    session loads the checklist, whatever language it edits.

    Example:
        >>> entry = ActiveSmell(
        ...     SmellId("SMELL-M3"), "Drift", "A drift.", None,
        ...     "Annotate.", ()
        ... )
        >>> neutral_trigger(entry, ["python"], ["python"])
        'A drift.'
        >>> every_language = ["python", "typescript"]
        >>> neutral_trigger(entry, ["typescript"], every_language)
        'A drift. Applies to: [typescript.md](typescript.md).'
    """
    sentence = neutral_sentence(entry.rule)
    links = language_document_links(adopters)
    if entry.quantity is not None:
        return f"{sentence} Numbers: {links}."
    if len(adopters) == len(every_language):
        return sentence
    return f"{sentence} Applies to: {links}."


def rule_table(rows: Sequence[TableRow], header: Sequence[str]) -> str:
    """Return one table per severity, each under its heading.

    Example:
        >>> row = TableRow(SmellId("SMELL-M6"), "MEDIUM", ("M6", "x"))
        >>> print(rule_table([row], ["ID", "Rule"]))
        ### MEDIUM — Fix when touching the file
        <BLANKLINE>
        | ID | Rule |
        |----|----|
        | M6 | x |
    """
    ordered = sorted(rows, key=row_order)
    sections = [
        severity_table(severity, ordered, header)
        for severity in SEVERITY_ORDER
        if any(row.severity == severity for row in ordered)
    ]
    return "\n\n".join(sections)


def severity_table(
    severity: Severity, rows: Sequence[TableRow], header: Sequence[str]
) -> str:
    """Return the heading and table of one severity's rows."""
    lines = [
        f"### {SEVERITY_HEADINGS[severity]}",
        "",
        f"| {' | '.join(header)} |",
        f"|{'|'.join('----' for _ in header)}|",
    ]
    cells = [row.cells for row in rows if row.severity == severity]
    return "\n".join([*lines, *(f"| {' | '.join(row)} |" for row in cells)])


def threshold_clause(language_name: str, rule: DerivedRule) -> str:
    """Return what one language file sets one measured rule's values to.

    Example:
        >>> rule = DerivedRule(
        ...     SmellId("SMELL-H1"), "HIGH", "", {"limit": 5}, "", (),
        ...     "checker",
        ... )
        >>> print(threshold_clause("go", rule))
        `rules/go.json` sets `limit` to 5, and the checker reports it
    """
    values = " and ".join(
        f"`{name}` to {value}" for name, value in rule.values.items()
    )
    reporter = REPORTER_CLAUSES[rule.enforcement]
    return f"`rules/{language_name}.json` sets {values}, {reporter}"


def adoption_clause(language_name: str, rule: DerivedRule) -> str:
    """Return that one language file adopts a rule, and who checks it.

    Example:
        >>> rule = DerivedRule(
        ...     SmellId("SMELL-M3"), "MEDIUM", "", {}, "", (),
        ...     "reviewer",
        ... )
        >>> print(adoption_clause("go", rule))
        `rules/go.json` adopts it, and a reviewer checks it
    """
    reporter = REPORTER_CLAUSES[rule.enforcement]
    return f"`rules/{language_name}.json` adopts it, {reporter}"
