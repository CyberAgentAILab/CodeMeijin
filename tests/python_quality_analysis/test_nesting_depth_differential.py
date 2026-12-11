"""Differential test: the SMELL-H2 detector against its specification.

``spec/nesting_depth.py`` is the normative rule — a slow,
obviously-correct recursive definition of the depth of an arbitrary
function. ``compute_nesting_depth`` is the fast implementation of it.
Neither is derived from the other, so their agreeing on a function
neither author chose is evidence about both; a disagreement means one of
them is wrong, and the specification decides which.

This is the shape ``docs/principles/specification_ssot.md`` prescribes
for a reference model (Example 6): run the same input through both and
compare. Without it the specification would be checked only by its own
anchors, which are points — and points are exactly what cannot pin a
rule over an unbounded domain.

The parametrized cases below are not anchors for the depth (the
specification's doctests are). They exist so that every construct, and
every composition decision the rule makes, is compared at least once
rather than left to the generator's luck.
"""

import ast

import pytest
from hypothesis import given
from python_source_strategies import (
    ALL_SHAPES,
    LEAF_KIND,
    PROPERTY_SETTINGS,
    StatementNode,
    any_body_node_lists,
    render_function_source,
)

from python_quality_analysis.nesting_analysis import compute_nesting_depth
from spec.nesting_depth import depth_of_function

# One source per composition decision the specification makes. The
# generator builds bodies out of assignments and comments, so nothing in
# it rejects, returns, or defines — the decisions those constructs drive
# are pinned here. It also renders every test as the bare name
# `condition`, so the decisions that turn on a test's *shape* — a
# conjunction, a disjunction, a case guard — have no other coverage
# either.
DISPUTED_SOURCES = {
    "siblings_take_the_maximum": (
        "def notify(sender, recipient):\n"
        "    if sender:\n"
        "        send(sender)\n"
        "    if recipient:\n"
        "        send(recipient)\n"
    ),
    "absent_clause_claims_nothing": (
        "def read_once(path):\n"
        "    try:\n"
        "        return open(path).read()\n"
        "    finally:\n"
        "        log('done')\n"
    ),
    "a_guard_does_not_enclose_what_follows": (
        "def first_active(customers):\n"
        "    for customer in customers:\n"
        "        if not customer.active:\n"
        "            continue\n"
        "        return customer\n"
    ),
    "a_guard_body_costs_its_own_level": (
        "def classify(value, fallback):\n"
        "    if value is None:\n"
        "        return\n"
        "    elif fallback:\n"
        "        pass\n"
    ),
    "a_valued_and_a_bare_return_cost_the_same": (
        "def clamp(value):\n    if value < 0:\n        return value\n"
        "    return 0\n"
    ),
    "elif_accumulates_the_earlier_negations": (
        "def label(first, second, third):\n"
        "    if first:\n"
        "        pass\n"
        "    elif second:\n"
        "        pass\n"
        "    elif third:\n"
        "        pass\n"
    ),
    "an_and_charges_every_conjunct": (
        "def use(child):\n"
        "    if isinstance(child, list) and child:\n"
        "        return child[0]\n"
    ),
    "an_or_charges_only_the_disjunction": (
        "def skip(child):\n"
        "    if not isinstance(child, list) or not child:\n"
        "        return None\n"
    ),
    "an_else_negates_by_de_morgan": (
        "def use(child):\n"
        "    if not isinstance(child, list) or not child:\n"
        "        return None\n"
        "    else:\n"
        "        return child[0]\n"
    ),
    "a_while_test_splits_like_an_if_but_its_else_does_not": (
        "def drain(queue, active):\n"
        "    while queue and active:\n"
        "        queue.pop()\n"
        "    else:\n"
        "        log('drained')\n"
    ),
    "a_case_guard_charges_its_conjuncts": (
        "def route(command, verbose, retries):\n"
        "    match command:\n"
        "        case str() if verbose and retries:\n"
        "            log(command)\n"
        "        case _:\n"
        "            pass\n"
    ),
    "a_real_else_goes_one_deeper": (
        "def label(first, second):\n"
        "    if first:\n"
        "        pass\n"
        "    else:\n"
        "        log('fallback')\n"
        "        if second:\n"
        "            pass\n"
    ),
    "every_case_sits_at_one_level": (
        "def route(command, payload):\n"
        "    match command:\n"
        "        case 'send':\n"
        "            if payload:\n"
        "                pass\n"
        "        case _:\n"
        "            if payload:\n"
        "                pass\n"
    ),
    "nested_def_resumes_the_incoming_depth": (
        "def outer(items):\n"
        "    if items:\n"
        "        for item in items:\n"
        "            def inner(value):\n"
        "                if value:\n"
        "                    for part in value:\n"
        "                        pass\n"
    ),
    "async_constructs_count_like_their_peers": (
        "async def gather(items, path):\n"
        "    async with open(path) as handle:\n"
        "        async for item in items:\n"
        "            if item:\n"
        "                handle.write(item)\n"
    ),
    "comprehensions_are_expressions": (
        "def flatten(rows):\n"
        "    return [cell for row in rows if row for cell in row]\n"
    ),
    "exception_groups_count_like_handlers": (
        "def retry(path):\n"
        "    try:\n"
        "        read(path)\n"
        "    except* OSError:\n"
        "        if path:\n"
        "            for attempt in range(3):\n"
        "                print(attempt)\n"
    ),
}


def _assert_agreement(source: str) -> None:
    """Fail unless the detector and the specification report the same
    depth."""
    function = ast.parse(source).body[0]
    specified = depth_of_function(function)
    detected = compute_nesting_depth(function)
    assert detected == specified, (
        f"detector says {detected}, specification says {specified}:\n{source}"
    )


@pytest.mark.parametrize("decision", sorted(DISPUTED_SOURCES))
def test_detector_matches_specification_on_each_composition_decision(
    decision: str,
) -> None:
    _assert_agreement(DISPUTED_SOURCES[decision])


@pytest.mark.parametrize("kind", sorted(ALL_SHAPES))
def test_detector_matches_specification_on_each_construct(kind: str) -> None:
    leaf = StatementNode(LEAF_KIND, "value = 1")
    _assert_agreement(
        render_function_source((StatementNode(kind, children=(leaf,)),))
    )


@PROPERTY_SETTINGS
@given(body_nodes=any_body_node_lists)
def test_detector_matches_specification_on_generated_functions(
    body_nodes: tuple[StatementNode, ...],
) -> None:
    _assert_agreement(render_function_source(body_nodes))
