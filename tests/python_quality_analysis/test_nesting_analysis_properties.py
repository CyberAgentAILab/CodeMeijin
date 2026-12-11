"""Property tests for compute_nesting_depth (SMELL-H2).

The example-based tests next door pin what the depth is for particular
snippets. These state the general rule those examples are witnesses of:
wrapping any function body in a construct shifts its depth by exactly
the level SMELL-H2 assigns to that construct, whatever the body
contains.

The law these properties sample is the reference model in
`spec/nesting_depth.py`, which defines the depth of an arbitrary
function. Each property here is one consequence of it: entering a body
at `entry_depth + <the facts the construct adds>` is what makes wrapping
shift the depth by the construct's level, and charging only the
statements a construct *encloses* is what makes a prepended guard leave
the rest of the body alone. `test_nesting_depth_differential.py`
compares the detector against that model directly; these properties
state the consequences a reader should be able to rely on without
reading it.

The expected shift comes from `BLOCK_SHAPES[...].nesting_weight`, which
records the taxonomy's table — not a value read back from the analyzer.
"""

import ast

from hypothesis import given
from hypothesis import strategies as st
from python_source_strategies import (
    BLOCK_SHAPES,
    INDENT,
    PROPERTY_SETTINGS,
    StatementNode,
    body_node_lists,
    indented,
    render_function_source,
)

from python_quality_analysis.nesting_analysis import compute_nesting_depth

# The single statements a one-line guard body can hold. None of them
# changes the count, which is the point: the deleted rule keyed on which
# of these "rejected", exempting `raise` and a bare `return` while
# charging a valued one. `pass` is in the sample precisely because it
# leaves nothing at all, so any surviving trace of that rule would show
# up as a difference here.
GUARD_BODY_STATEMENTS = (
    "return",
    "return 'early'",
    "raise ValueError",
    "pass",
)


def _depth_of(source: str) -> int:
    """Nesting depth of the single function defined in source."""
    function = ast.parse(source).body[0]
    assert isinstance(function, ast.FunctionDef)
    return compute_nesting_depth(function)


def _with_prefix(source: str, prefix_lines: tuple[str, ...]) -> str:
    """Insert lines at the top of the function body, keeping the rest
    intact."""
    signature, _, body = source.partition("\n")
    prefix = [indented(line, len(INDENT)) for line in prefix_lines]
    return "\n".join([signature, *prefix]) + "\n" + body


def _with_wrapper(source: str, header: str) -> str:
    """Re-indent the whole function body one step under a block
    header."""
    signature, _, body = source.partition("\n")
    inner = [indented(line, len(INDENT)) for line in body.split("\n") if line]
    return "\n".join([signature, indented(header, len(INDENT)), *inner]) + "\n"


@PROPERTY_SETTINGS
@given(body_nodes=body_node_lists, kind=st.sampled_from(sorted(BLOCK_SHAPES)))
def test_wrapping_the_body_shifts_depth_by_the_constructs_level(
    body_nodes: tuple[StatementNode, ...], kind: str
) -> None:
    plain = render_function_source(body_nodes)
    wrapped = render_function_source(
        (StatementNode(kind, children=body_nodes),)
    )
    expected_shift = BLOCK_SHAPES[kind].nesting_weight
    assert _depth_of(wrapped) == _depth_of(plain) + expected_shift


@PROPERTY_SETTINGS
@given(
    body_nodes=body_node_lists,
    guard_body=st.sampled_from(GUARD_BODY_STATEMENTS),
)
def test_prepending_a_guard_raises_a_flat_body_to_one_and_shifts_nothing(
    body_nodes: tuple[StatementNode, ...], guard_body: str
) -> None:
    # Two claims in one equation. The guard's own body sits at 1, so a
    # flat body comes up to 1; and the guard encloses nothing after it,
    # so a body that already went deeper is not shifted at all. What the
    # guard hands back is not part of either claim, which is why
    # `guard_body` varies.
    plain = render_function_source(body_nodes)
    guarded = _with_prefix(plain, ("if condition:", INDENT + guard_body))
    assert _depth_of(guarded) == max(_depth_of(plain), 1)


@PROPERTY_SETTINGS
@given(body_nodes=body_node_lists, extra_conjuncts=st.integers(0, 3))
def test_each_conjunct_of_a_test_adds_one_level(
    body_nodes: tuple[StatementNode, ...], extra_conjuncts: int
) -> None:
    # `and` is the only thing varying, so the shift measures conjuncts
    # alone.
    test = " and ".join(["condition"] * (extra_conjuncts + 1))
    plain = render_function_source(body_nodes)
    wrapped = _with_wrapper(plain, f"if {test}:")
    assert _depth_of(wrapped) == _depth_of(plain) + extra_conjuncts + 1


@PROPERTY_SETTINGS
@given(body_nodes=body_node_lists, extra_disjuncts=st.integers(0, 3))
def test_a_disjunction_adds_one_level_however_many_disjuncts(
    body_nodes: tuple[StatementNode, ...], extra_disjuncts: int
) -> None:
    # `or` short-circuits, so the body can rely on the disjunction and
    # nothing more — the counterpart to the conjunction law above.
    test = " or ".join(["condition"] * (extra_disjuncts + 1))
    plain = render_function_source(body_nodes)
    wrapped = _with_wrapper(plain, f"if {test}:")
    assert _depth_of(wrapped) == _depth_of(plain) + 1


@PROPERTY_SETTINGS
@given(body_nodes=body_node_lists)
def test_depth_is_never_negative(
    body_nodes: tuple[StatementNode, ...],
) -> None:
    assert _depth_of(render_function_source(body_nodes)) >= 0
