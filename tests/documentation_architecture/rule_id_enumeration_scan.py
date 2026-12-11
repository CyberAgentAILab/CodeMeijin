"""The scans that find rule IDs written by hand: a list of them, and
each one written out.

This module decides questions about one string of source or markdown. It
opens no file, and it knows nothing about which files must be clean.

``test_rule_id_enumerations.py`` asserts that the repository holds no
such list outside the registry files, and an empty result is what a
clean repository produces. A scan that matches nothing produces the same
empty result, so the same file also runs each scan on input of its own.
"""

import ast
import io
import itertools
import re
import tokenize
from typing import NamedTuple
from xml.etree import ElementTree

from markdown_structure.rendered_tree import (
    rendered_tree,
    source_lines,
    visible_text,
)

# Code spells an ID whole, so a string is an ID only when it is nothing
# else.
_CODE_ID = re.compile(r"SMELL-[A-Z][0-9]+|T[0-9]+")
# An ID inside a longer string, such as a file name, is still written
# out, so only a letter or a digit ends one.
_WRITTEN_ID = re.compile(
    r"(?<![\w-])(?:SMELL-[A-Z][0-9]+|T[0-9]+)(?![0-9A-Za-z])"
)

# cmark-gfm renders a code block, and only a code block, as a <pre>
# element.
_CODE_BLOCK_TAG = "pre"

# Prose also writes the short form, as in "H2", and decorates an ID with
# code spans, emphasis or a link around it.
_PROSE_ID = r"(?:SMELL-[CHM][0-9]+|[CHM][0-9]+|T[0-9]+)"
_OPENER = r"[`*\[]*"
_CLOSER = r"[`*\]]*(?:\([^)\s]*\))?"
_JOINER = r"\s*(?:,\s*(?:and|or)\b|,|/|–|\band\b|\bor\b)\s*"
_ID_RUN = re.compile(
    rf"(?<![\w-]){_OPENER}{_PROSE_ID}{_CLOSER}"
    rf"(?:{_JOINER}{_OPENER}{_PROSE_ID}{_CLOSER})+(?![\w-])"
)
_ID_TOKEN = re.compile(rf"(?<![\w-]){_PROSE_ID}(?![\w-])")
_LINE_LED_BY_ID = re.compile(
    rf"^\s*(?:[-*]|\d+\.|\|)\s*{_OPENER}({_PROSE_ID})(?![\w-])"
)
# An indented line that opens no item continues the item above it. The
# indent is matched possessively: with a plain ``\s+``, the engine gives
# back one space so that the lookahead sees a space instead of the
# marker, and every indented item reads as a continuation.
_CONTINUATION = re.compile(r"^\s++(?![-*]\s|\d+\.\s|\|)")
# The rendered text of a list item or a table row, which the renderer
# has already stripped of markers, emphasis, code spans and links.
_TEXT_LED_BY_ID = re.compile(rf"\s*({_PROSE_ID})(?![\w-])")
# The elements whose children are the items of one list or table.
_ITEM_TAG_OF_PARENT = {"ul": "li", "ol": "li", "table": "tr"}

# Two IDs on one line are often a single cross-reference, such as a
# smell and the rule that absorbed it. Three are a list.
DENSE_LINE_IDS = 3

_DOCUMENTED_NODES = (
    ast.Module,
    ast.ClassDef,
    ast.FunctionDef,
    ast.AsyncFunctionDef,
)
_COLLECTION_NODES = (ast.List, ast.Tuple, ast.Set)
FAKE_ID_BUILDERS = ("fake_smell_id", "fake_transformation_id")


class IdCollection(NamedTuple):
    """A collection literal in Python source that holds two or more
    IDs."""

    line: int
    rule_ids: tuple[str, ...]
    enclosing_function: str
    is_asserted: bool


class ProseEnumeration(NamedTuple):
    """A place in prose that lists rule IDs, with the IDs it names."""

    line: int
    excerpt: str


class FakeIdCall(NamedTuple):
    """A call that builds a fake ID, with the literal it passes."""

    builder: str
    argument: str


def collection_elements(node: ast.AST) -> list[ast.expr | None]:
    """Return the elements of a collection literal, or of nothing else.

    A dict contributes its keys and its values, since a list of IDs can
    sit on either side of a mapping.

    Example:
        >>> len(collection_elements(ast.parse("[1, 2]").body[0].value))
        2
    """
    if isinstance(node, ast.Dict):
        return [*node.keys, *node.values]
    if isinstance(node, _COLLECTION_NODES):
        return list(node.elts)
    return []


def rule_ids_among(elements: list[ast.expr | None]) -> tuple[str, ...]:
    """Return the elements that are string constants spelling one ID.

    Example:
        >>> node = ast.parse("['SMELL-H2', 'H2', 'SMELL-H2x']").body[0]
        >>> rule_ids_among(collection_elements(node.value))
        ('SMELL-H2',)
    """
    return tuple(
        element.value
        for element in elements
        if isinstance(element, ast.Constant)
        and isinstance(element.value, str)
        and _CODE_ID.fullmatch(element.value)
    )


def asserted_node_ids(tree: ast.AST) -> set[int]:
    """Return the identity of every node inside an ``assert``."""
    return {
        id(node)
        for statement in ast.walk(tree)
        if isinstance(statement, ast.Assert)
        for node in ast.walk(statement)
    }


def enclosing_function_names(tree: ast.AST) -> dict[int, str]:
    """Return the innermost function around each node, by node
    identity.

    ``ast.walk`` reaches an outer function before the functions inside
    it, so an inner function's name replaces the outer one.
    """
    return {
        id(node): function.name
        for function in ast.walk(tree)
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
        for node in ast.walk(function)
    }


def id_collections(source: str) -> list[IdCollection]:
    """Return every collection literal in ``source`` naming two or more
    IDs.

    Example:
        >>> found = id_collections("x = ['SMELL-H1', 'SMELL-H2']")
        >>> [collection.line for collection in found]
        [1]
    """
    tree = ast.parse(source)
    asserted = asserted_node_ids(tree)
    owners = enclosing_function_names(tree)
    return [
        IdCollection(
            getattr(node, "lineno"),
            rule_ids,
            owners.get(id(node), ""),
            id(node) in asserted,
        )
        for node in ast.walk(tree)
        if len(rule_ids := rule_ids_among(collection_elements(node))) >= 2
    ]


def written_rule_ids(source: str) -> list[str]:
    """Return every rule ID ``source`` spells out, in order.

    A fake built by ``fake_smell_id`` passes only its suffix, so the
    source never spells it out.

    Example:
        >>> written_rule_ids("check('SMELL-H2', fake_smell_id('Z9'))")
        ['SMELL-H2']
    """
    return _WRITTEN_ID.findall(source)


def fake_id_calls(source: str) -> list[FakeIdCall]:
    """Return every call to a fake-ID builder that passes a literal.

    Example:
        >>> fake_id_calls("fake_smell_id('Z9')")
        [FakeIdCall(builder='fake_smell_id', argument='Z9')]
    """
    return [
        FakeIdCall(node.func.id, node.args[0].value)
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in FAKE_ID_BUILDERS
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    ]


def markdown_prose_lines(markdown: str) -> list[str]:
    """Return the lines of ``markdown`` with every code block blanked.

    A code block shows what a tool prints or what a file holds, so an
    ID inside one is an example, not a list a reader keeps up to date.

    A fence may hold a shorter fence, and a block may be fenced with
    tildes or indented, so the lines come from a renderer instead of a
    pattern: GitHub's cmark-gfm marks each block with the lines it
    spans.

    Example:
        >>> markdown_prose_lines("C1\\n```\\nH2\\n```\\nM1")
        ['C1', '', '', '', 'M1']
    """
    code_lines = {
        line_number
        for block in rendered_tree(markdown).iter(_CODE_BLOCK_TAG)
        for line_number in source_lines(block)
    }
    return [
        "" if line_number in code_lines else line
        for line_number, line in enumerate(markdown.split("\n"), 1)
    ]


def without_doctests(lines: list[str]) -> list[str]:
    """Blank each doctest example and its output, up to a blank line.

    Example:
        >>> without_doctests(["Text", ">>> f()", "C1", "", "More"])
        ['Text', '', '', '', 'More']
    """
    kept = []
    is_in_example = False
    for line in lines:
        is_example_line = is_in_example or line.lstrip().startswith(">>>")
        is_in_example = is_example_line and bool(line.strip())
        kept.append("" if is_in_example else line)
    return kept


def docstring_lines(source: str) -> list[tuple[int, str]]:
    """Return each line of each docstring in ``source``, with its line
    number, doctests blanked."""
    first_statements = [
        node.body[0]
        for node in ast.walk(ast.parse(source))
        if isinstance(node, _DOCUMENTED_NODES) and node.body
    ]
    docstrings = [
        (statement.lineno, statement.value.value)
        for statement in first_statements
        if isinstance(statement, ast.Expr)
        and isinstance(statement.value, ast.Constant)
        and isinstance(statement.value.value, str)
    ]
    return [
        (first_line + offset, line)
        for first_line, docstring in docstrings
        for offset, line in enumerate(without_doctests(docstring.split("\n")))
    ]


def comment_lines(source: str) -> list[tuple[int, str]]:
    """Return each comment in ``source`` with its line number."""
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    return [
        (token.start[0], token.string)
        for token in tokens
        if token.type == tokenize.COMMENT
    ]


def python_prose_lines(source: str) -> list[str]:
    """Return the lines of ``source`` keeping only docstrings and
    comments.

    Example:
        >>> python_prose_lines("x = 'C1, H2'  # H3\\n")
        ['# H3', '']
    """
    prose = [""] * len(source.split("\n"))
    for line_number, text in docstring_lines(source) + comment_lines(source):
        prose[line_number - 1] = text
    return prose


def rule_id_excerpt(text: str) -> str:
    """Return the IDs ``text`` names, as written, separated by spaces.

    Example:
        >>> rule_id_excerpt("[C1](x.md), `SMELL-H2` and T3")
        'C1 SMELL-H2 T3'
    """
    return " ".join(_ID_TOKEN.findall(text))


def id_runs(lines: list[str]) -> list[ProseEnumeration]:
    """Return each run of two or more IDs joined by a list separator.

    Example:
        >>> id_runs(["Rules C1, C3 and H1–H13 apply."])
        [ProseEnumeration(line=1, excerpt='C1 C3 H1 H13')]
    """
    text = "\n".join(lines)
    return [
        ProseEnumeration(
            text.count("\n", 0, match.start()) + 1,
            rule_id_excerpt(match.group()),
        )
        for match in _ID_RUN.finditer(text)
    ]


def dense_lines(lines: list[str]) -> list[ProseEnumeration]:
    """Return each line naming ``DENSE_LINE_IDS`` or more distinct IDs.

    Example:
        >>> dense_lines(["C1 (size), H1 (width) and H2 (depth)"])
        [ProseEnumeration(line=1, excerpt='C1 H1 H2')]
    """
    return [
        ProseEnumeration(line_number, rule_id_excerpt(line))
        for line_number, line in enumerate(lines, 1)
        if len(set(_ID_TOKEN.findall(line))) >= DENSE_LINE_IDS
    ]


def item_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Return each line that could open an item, with its line number.

    A loose list puts a blank line between its items, and an item may
    wrap onto indented lines; neither ends the list, so both are left
    out. A line of text at the margin is kept, and it ends the list.

    Example:
        >>> item_lines(["- C1 a", "", "  more", "Text", "- H2 b"])
        [(1, '- C1 a'), (4, 'Text'), (5, '- H2 b')]
    """
    return [
        (line_number, line)
        for line_number, line in enumerate(lines, 1)
        if line.strip() and not _CONTINUATION.match(line)
    ]


def id_led_blocks(lines: list[str]) -> list[ProseEnumeration]:
    """Return each block of two or more list items or table rows that
    each open with an ID.

    Example:
        >>> id_led_blocks(["| C1 — a |", "| H4 — b |", "text"])
        [ProseEnumeration(line=1, excerpt='C1 H4')]
    """
    items = item_lines(lines)
    leaders = [_LINE_LED_BY_ID.match(line) for _, line in items]
    starts = [
        index
        for index in range(len(items) - 1)
        if leaders[index]
        and leaders[index + 1]
        and (index == 0 or not leaders[index - 1])
    ]
    return [
        ProseEnumeration(items[start][0], leading_ids(leaders[start:]))
        for start in starts
    ]


def leading_ids(leaders: list[re.Match[str] | None]) -> str:
    """Return the opening IDs of the leading run of ID-led lines."""
    block = itertools.takewhile(lambda leader: leader is not None, leaders)
    return " ".join(leader.group(1) for leader in block if leader)


def prose_enumerations(lines: list[str]) -> list[ProseEnumeration]:
    """Return every place in the prose of a Python file that lists rule
    IDs, once each.

    A docstring or a comment is not a Markdown document, so its list
    items and table rows are read from the lines.

    Example:
        >>> prose_enumerations(["Only SMELL-H2 applies here."])
        []
    """
    runs = id_runs(lines)
    dense = dense_lines(lines)
    blocks = id_led_blocks(lines)
    return sorted(set(runs + dense + blocks))


def items_of(parent: ElementTree.Element) -> list[ElementTree.Element]:
    """Return the items of one rendered list or table, in order.

    A table's header row is one of its rows: a header that opens with
    an ID is part of the same list.
    """
    item_tag = _ITEM_TAG_OF_PARENT[parent.tag]
    if item_tag == "tr":
        return list(parent.iter(item_tag))
    return [child for child in parent if child.tag == item_tag]


def leading_id(item: ElementTree.Element) -> str | None:
    """Return the ID one list item or table row opens with, as
    written, or None.

    Example:
        >>> item = rendered_tree("- [`H2`](a.md): depth").find("ul/li")
        >>> leading_id(item)
        'H2'
    """
    match = _TEXT_LED_BY_ID.match(visible_text(item))
    return match.group(1) if match else None


def id_led_runs(parent: ElementTree.Element) -> list[ProseEnumeration]:
    """Return each run of two or more items in one list or table that
    each open with an ID.

    Example:
        >>> tree = rendered_tree("|a|\\n|-|\\n|C1|\\n|H4|")
        >>> id_led_runs(tree.find("table"))
        [ProseEnumeration(line=3, excerpt='C1 H4')]
    """
    led = [(item, leading_id(item)) for item in items_of(parent)]
    groups = itertools.groupby(led, key=lambda pair: pair[1] is not None)
    runs = [list(group) for is_led, group in groups if is_led]
    return [
        ProseEnumeration(
            source_lines(run[0][0]).start,
            " ".join(rule_id for _, rule_id in run if rule_id),
        )
        for run in runs
        if len(run) >= 2
    ]


def markdown_enumerations(markdown: str) -> list[ProseEnumeration]:
    """Return every place in a Markdown document that lists rule IDs,
    once each.

    A run of IDs in a sentence is read from the lines outside code
    blocks. A list or a table is read from the rendered document, so a
    nested list, a loose list and a wrapped item need no rule of their
    own.

    Example:
        >>> markdown_enumerations("- Rules\\n  - T1: a\\n  - T4: b")
        [ProseEnumeration(line=2, excerpt='T1 T4')]
    """
    lines = markdown_prose_lines(markdown)
    parents = [
        element
        for element in rendered_tree(markdown).iter()
        if element.tag in _ITEM_TAG_OF_PARENT
    ]
    runs = id_runs(lines)
    dense = dense_lines(lines)
    items = [run for parent in parents for run in id_led_runs(parent)]
    return sorted(set(runs + dense + items))
