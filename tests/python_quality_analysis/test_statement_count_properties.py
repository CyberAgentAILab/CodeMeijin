"""Property tests for the SMELL-C1 statement count.

The doctests in `spec/statement_count.py` pin the count for particular
snippets. These state the general rules those snippets are witnesses of,
over the whole domain of generated functions — the rules a reader should
be able to rely on without reading the recursion.

Each is a metamorphic law: it never names a correct count, only how a
count must *not* change when the source is transformed. That is what
makes them independent of the definition they check. The three
transformations are the ones the milestone exists for — reformatting
must be free, and extraction must move load rather than hide or create
it.
"""

import ast

from hypothesis import given
from python_source_strategies import (
    INDENT,
    LEAF_KIND,
    PROPERTY_SETTINGS,
    StatementNode,
    any_body_node_lists,
    indented,
    render_function_source,
)

from spec.statement_count import count_of_function, count_of_source

# Lines that occupy the body without stating a step: a comment, a blank,
# and a string literal on its own. The literal is included in both
# positions the transformation below inserts, so it is charged nothing
# as a docstring and nothing anywhere else — which is why the rule needs
# no positional test.
UNCOUNTED_LINES = ("# a note", "", "'a note'")

# The same assignment written flat and as a formatter would wrap it.
# Both are one step; only the physical-line count they replaced told
# them apart.
FLAT_CALL = ("handle = open(path)",)
WRAPPED_CALL = ("handle = open(", INDENT + "path,", ")")

EMPTY_BODY_SOURCE = render_function_source(())


def _uncounted_nodes() -> tuple[StatementNode, ...]:
    """The uncounted lines as body nodes, ready to splice into a
    body."""
    return tuple(StatementNode(LEAF_KIND, text) for text in UNCOUNTED_LINES)


def _with_suffix(source: str, suffix_lines: tuple[str, ...]) -> str:
    """Append lines at the end of the body, changing nothing else."""
    appended = [indented(line, len(INDENT)) for line in suffix_lines]
    return source + "\n".join(appended) + "\n"


def _nested_definition_of(source: str) -> ast.stmt:
    """Return the nested definition that opens the body of source."""
    outer = ast.parse(source).body[0]
    assert isinstance(outer, ast.FunctionDef)
    return outer.body[0]


@PROPERTY_SETTINGS
@given(body_nodes=any_body_node_lists)
def test_comments_blanks_and_bare_strings_are_free(
    body_nodes: tuple[StatementNode, ...],
) -> None:
    plain = render_function_source(body_nodes)
    padded = render_function_source(
        (*_uncounted_nodes(), *body_nodes, *_uncounted_nodes())
    )
    assert count_of_source(padded) == count_of_source(plain)


@PROPERTY_SETTINGS
@given(body_nodes=any_body_node_lists)
def test_wrapping_one_call_across_lines_costs_what_writing_it_flat_costs(
    body_nodes: tuple[StatementNode, ...],
) -> None:
    plain = render_function_source(body_nodes)
    flat = _with_suffix(plain, FLAT_CALL)
    wrapped = _with_suffix(plain, WRAPPED_CALL)
    assert count_of_source(flat) == count_of_source(plain) + 1
    assert count_of_source(wrapped) == count_of_source(flat)


@PROPERTY_SETTINGS
@given(body_nodes=any_body_node_lists)
def test_extraction_moves_the_count_out_rather_than_removing_it(
    body_nodes: tuple[StatementNode, ...],
) -> None:
    # Two halves of one claim. Whatever the body held, the function it
    # was extracted from now pays two steps for it — the definition and
    # the call — so the outer count no longer depends on the body at
    # all; and the body it moved into carries exactly what it carried
    # before. Extraction relocates load, which is why it always helps
    # the caller and never claims the work went away.
    plain = render_function_source(body_nodes)
    extracted = render_function_source(
        (
            StatementNode("nested_def", children=body_nodes),
            StatementNode(LEAF_KIND, "inner()"),
        )
    )
    inner = _nested_definition_of(extracted)
    assert count_of_source(extracted) == count_of_source(EMPTY_BODY_SOURCE) + 2
    assert count_of_function(inner) == count_of_source(plain)
