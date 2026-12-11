"""Hypothesis strategies that build small, parseable Python functions.

The analyzers under test take *arbitrary Python source* as input, so the
laws about them are quantified over that domain. This module produces a
modest but structurally varied slice of it: functions whose bodies mix
plain statements, comment lines, blank lines, and every compound
statement the SMELL-H2 counting rule names. The sources are only ever
parsed, never executed, so a statement such as ``print(value)`` before
``value`` exists is fine.

``nesting_weight`` on each shape is the number of facts a body is
entered under inside that construct, per "What counts as a level" in
docs/smells/SMELL-H2.md — not a value read back from the analyzer. It
is the oracle the nesting properties quantify over, so it is recorded
here as a reviewed constant rather than derived from the code.

Determinism: property failures must be reproducible on a commit that did
not change, so every property in this package uses
``PROPERTY_SETTINGS``, which derives its inputs from the test rather
than from a moving seed.
"""

from typing import NamedTuple

from hypothesis import settings
from hypothesis import strategies as st

PROPERTY_SETTINGS = settings(derandomize=True, max_examples=200)

INDENT = "    "

# Statements that carry code, so a block made of them is never empty.
CODE_STATEMENTS = ("value = 1", "print(value)", "value = value + 1")

# Lines that occupy a line number without being a statement.
IGNORED_LINES = ("# a note", "")

# Names the rendered function takes, so every generated statement
# resolves.
FUNCTION_SIGNATURE = "def generated(condition, items, path, subject):"


class BlockShape(NamedTuple):
    """How one compound statement renders around a generated child body.

    Attributes:
        header: lines opening the block, relative to the block's own
        indent. body_indent_steps: how many indent steps the child body
        sits below the
            header — two for ``match``, whose body lives inside a
            ``case``.
        trailer: lines closing the block, at the header's indent.
        nesting_weight: levels this construct adds, per SMELL-H2.
    """

    header: tuple[str, ...]
    body_indent_steps: int
    trailer: tuple[str, ...]
    nesting_weight: int


BLOCK_SHAPES = {
    "if": BlockShape(("if condition:",), 1, (), 1),
    "for": BlockShape(("for item in items:",), 1, (), 1),
    "while": BlockShape(("while condition:",), 1, (), 1),
    "with": BlockShape(("with open(path) as handle:",), 1, (), 0),
    "try": BlockShape(("try:",), 1, ("finally:", INDENT + "pass"), 0),
    "except": BlockShape(
        ("try:", INDENT + "pass", "except ValueError:"), 1, (), 1
    ),
    "except_group": BlockShape(
        ("try:", INDENT + "pass", "except* ValueError:"), 1, (), 1
    ),
    "match": BlockShape(("match subject:", INDENT + "case _:"), 2, (), 1),
    # A case guard is an arbitrary predicate rather than part of the
    # pattern, so it is charged on top of the case's own level. Nothing
    # else here renders a guard, and the detector ignored
    # `match_case.guard` until the counting rule was derived from the
    # definition.
    "match_guarded": BlockShape(
        ("match subject:", INDENT + "case _ if condition:"), 2, (), 2
    ),
    # Shapes that put the generated body in a clause rather than in the
    # block's own body. Without them nothing exercises an else, an elif,
    # or a clause that was written but empty of nesting.
    "if_else": BlockShape(
        ("if condition:", INDENT + "pass", "else:"), 1, (), 1
    ),
    # An elif is an else holding an if: it charges the first test's
    # negation and then its own, so it weighs two, not one.
    "elif": BlockShape(
        ("if condition:", INDENT + "pass", "elif condition:"), 1, (), 2
    ),
    "else_block": BlockShape(
        ("if condition:", INDENT + "pass", "else:", INDENT + "value = 1"),
        1,
        (),
        1,
    ),
    "for_else": BlockShape(
        ("for item in items:", INDENT + "pass", "else:"), 1, (), 1
    ),
    "while_else": BlockShape(
        ("while condition:", INDENT + "pass", "else:"), 1, (), 1
    ),
    "try_else": BlockShape(
        (
            "try:",
            INDENT + "pass",
            "except ValueError:",
            INDENT + "pass",
            "else:",
        ),
        1,
        (),
        1,
    ),
}

# A def or a class resets the depth of what it encloses instead of
# shifting it, so wrapping a body in one does not move the depth by a
# fixed weight the way every BLOCK_SHAPES entry does. They are generated
# only where a whole function is built, never where a wrapping law is
# asserted.
SCOPE_SHAPES = {
    "nested_def": BlockShape(("def inner():",), 1, (), 0),
    "nested_class": BlockShape(("class Inner:",), 1, (), 0),
}

ALL_SHAPES = BLOCK_SHAPES | SCOPE_SHAPES

LEAF_KIND = "leaf"


class StatementNode(NamedTuple):
    """One generated statement: a leaf line, or a block wrapping more
    nodes."""

    kind: str
    text: str = ""
    children: tuple["StatementNode", ...] = ()


def indented(text: str, indent: int) -> str:
    """Return the line at the given indent, keeping blank lines truly
    blank.

    Example:
        >>> indented("value = 1", 4)
        '    value = 1'
        >>> indented("", 4)
        ''
    """
    if not text:
        return ""
    return " " * indent + text


def render_statement(node: StatementNode, indent: int) -> list[str]:
    """Render one statement node as source lines at the given indent.

    Example:
        >>> leaf = StatementNode("leaf", "x = 1")
        >>> node = StatementNode("if", children=(leaf,))
        >>> render_statement(node, 0)
        ['if condition:', '    x = 1', '    value = 1']
    """
    if node.kind == LEAF_KIND:
        return [indented(node.text, indent)]
    shape = ALL_SHAPES[node.kind]
    body_indent = indent + len(INDENT) * shape.body_indent_steps
    header = [indented(line, indent) for line in shape.header]
    trailer = [indented(line, indent) for line in shape.trailer]
    return header + render_body(node.children, body_indent) + trailer


def render_body(nodes: tuple[StatementNode, ...], indent: int) -> list[str]:
    """Render a block body, always closing with a statement that carries
    code.

    The closing statement keeps a body legal when the generated nodes
    are all comments or blank lines, which Python rejects as an empty
    block.

    Example:
        >>> render_body((StatementNode("leaf", "# only a comment"),), 4)
        ['    # only a comment', '    value = 1']
    """
    lines: list[str] = []
    for node in nodes:
        lines.extend(render_statement(node, indent))
    lines.append(indented(CODE_STATEMENTS[0], indent))
    return lines


def render_function_source(body_nodes: tuple[StatementNode, ...]) -> str:
    """Render a complete, parseable function definition from body nodes.

    Example:
        >>> leaf = StatementNode("leaf", "x = 1")
        >>> print(render_function_source((leaf,)))
        def generated(condition, items, path, subject):
            x = 1
            value = 1
        <BLANKLINE>
    """
    lines = [FUNCTION_SIGNATURE, *render_body(body_nodes, len(INDENT))]
    return "\n".join(lines) + "\n"


def _build_block(kind: str, children: list[StatementNode]) -> StatementNode:
    """Assemble a block node from a kind and its generated children."""
    return StatementNode(kind, children=tuple(children))


leaf_nodes = st.sampled_from(CODE_STATEMENTS + IGNORED_LINES).map(
    lambda text: StatementNode(LEAF_KIND, text=text)
)


def _trees_over(shape_names: list[str]) -> st.SearchStrategy[StatementNode]:
    """Statement trees whose blocks are drawn from the named shapes."""
    return st.recursive(
        leaf_nodes,
        lambda children: st.builds(
            _build_block,
            st.sampled_from(shape_names),
            st.lists(children, max_size=2),
        ),
        max_leaves=6,
    )


statement_trees = _trees_over(sorted(BLOCK_SHAPES))

body_node_lists = st.lists(statement_trees, max_size=3).map(tuple)

function_sources = body_node_lists.map(render_function_source)

# The widest domain the strategies reach: every block shape plus nested
# scopes. Used where a claim must hold for arbitrary Python rather than
# for a wrapping construct with a known level.
any_body_node_lists = st.lists(
    _trees_over(sorted(ALL_SHAPES)), max_size=3
).map(tuple)

any_function_sources = any_body_node_lists.map(render_function_source)
