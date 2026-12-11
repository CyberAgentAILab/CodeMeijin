"""Differential test: the SMELL-C1 counter against its specification.

``spec/statement_count.py`` is the normative rule — a recursive
definition of how many statements an arbitrary function holds.
``count_function_statements`` is the implementation of it. The two
traverse differently: the model walks every child node and steps through
clause holders, while the counter reads named clause attributes. So
their agreeing on a function neither author chose is evidence about
both, and a disagreement means one is wrong — the specification decides
which.

This is the shape ``docs/principles/specification_ssot.md`` prescribes
for a reference model (Example 6): run the same input through both and
compare. The laws the rule itself obeys are in
``test_statement_count_properties.py``; those hold the model, this holds
the counter to the model.

The parametrized cases below are not anchors for the count (the
specification's doctests are). They exist so that every decision the
rule makes is compared at least once rather than left to the generator's
luck: the generator writes no docstrings, no decorators, no wrapped
calls, and never puts two statements on one physical line.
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

from python_quality_analysis.statement_counting import (
    count_function_statements,
)
from spec.statement_count import count_of_function

DISPUTED_SOURCES = {
    "a_docstring_is_prose": (
        "def clamp(value, limit):\n"
        '    """Return value, capped at limit."""\n'
        "    return min(value, limit)\n"
    ),
    "a_bare_string_below_the_docstring_is_prose_too": (
        "def clamp(value, limit):\n"
        '    """Return value, capped at limit."""\n'
        '    "a second literal, charged the same nothing"\n'
        "    return min(value, limit)\n"
    ),
    "a_string_that_is_used_is_a_step": (
        "def label(prefix):\n    name = 'total'\n    return prefix + name\n"
    ),
    "wrapping_a_call_across_lines_costs_one": (
        "def report(name, total, limit):\n"
        "    raise ValueError(\n"
        "        f'{name} reported {total}, '\n"
        "        f'over the limit of {limit}'\n"
        "    )\n"
    ),
    "a_decorator_is_not_a_statement_of_the_body": (
        "@cache\n@staticmethod\ndef square(value):\n    return value * value\n"
    ),
    "two_statements_on_one_line_cost_two": (
        "def swap(left, right):\n"
        "    first = left; second = right\n"
        "    return second\n"
    ),
    "a_one_line_compound_costs_two": (
        "def clamp(value):\n    if value < 0: return 0\n    return value\n"
    ),
    "an_elif_chain_charges_every_branch": (
        "def label(first, second, third):\n"
        "    if first:\n"
        "        return 'first'\n"
        "    elif second:\n"
        "        return 'second'\n"
        "    elif third:\n"
        "        return 'third'\n"
        "    return 'none'\n"
    ),
    "a_real_else_costs_only_its_body": (
        "def label(first):\n"
        "    if first:\n"
        "        return 'first'\n"
        "    else:\n"
        "        return 'other'\n"
    ),
    "a_case_header_costs_nothing": (
        "def route(command, payload):\n"
        "    match command:\n"
        "        case 'send':\n"
        "            return payload\n"
        "        case 'drop':\n"
        "            return None\n"
        "        case _:\n"
        "            raise ValueError(command)\n"
    ),
    "a_case_guard_costs_nothing_either": (
        "def route(command, verbose):\n"
        "    match command:\n"
        "        case str() if verbose:\n"
        "            return command\n"
    ),
    "every_try_clause_is_counted_but_no_handler_header": (
        "def read_once(path):\n"
        "    try:\n"
        "        return open(path).read()\n"
        "    except OSError:\n"
        "        return ''\n"
        "    except ValueError:\n"
        "        return ''\n"
        "    else:\n"
        "        log('read')\n"
        "    finally:\n"
        "        log('done')\n"
    ),
    "exception_groups_count_like_handlers": (
        "def read_once(path):\n"
        "    try:\n"
        "        return open(path).read()\n"
        "    except* OSError:\n"
        "        return ''\n"
    ),
    "a_nested_def_costs_one_however_long_it_is": (
        "def outer(rows):\n"
        "    def total(row):\n"
        "        counted = 0\n"
        "        for cell in row:\n"
        "            counted += cell\n"
        "        return counted\n"
        "    return [total(row) for row in rows]\n"
    ),
    "a_nested_class_costs_one_too": (
        "def outer(value):\n"
        "    class Holder:\n"
        "        slot = value\n"
        "        other = value\n"
        "    return Holder\n"
    ),
    "expressions_inside_a_statement_cost_nothing": (
        "def flatten(rows, fallback):\n"
        "    picked = [cell for row in rows if row for cell in row]\n"
        "    return picked or (fallback if fallback else [])\n"
    ),
    "a_lambda_body_is_an_expression": (
        "def make_adder(offset):\n    return lambda value: value + offset\n"
    ),
    "async_constructs_count_like_their_peers": (
        "async def gather(items, path):\n"
        "    async with open(path) as handle:\n"
        "        async for item in items:\n"
        "            await handle.write(item)\n"
    ),
    "declarations_and_deletions_are_steps": (
        "def reset(mapping):\n"
        "    global COUNTER\n"
        "    assert mapping\n"
        "    del mapping['stale']\n"
        "    COUNTER = 0\n"
    ),
    "a_with_holding_several_items_is_one_step": (
        "def copy_file(source, target):\n"
        "    with open(source) as reader, open(target, 'w') as writer:\n"
        "        writer.write(reader.read())\n"
    ),
    "a_body_that_only_passes_costs_one": ("def ignore(value):\n    pass\n"),
}


def _assert_agreement(source: str) -> None:
    """Fail unless the counter and the specification report the same
    count."""
    function = ast.parse(source).body[0]
    assert isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
    specified = count_of_function(function)
    counted = count_function_statements(function)
    assert counted == specified, (
        f"counter says {counted}, specification says {specified}:\n{source}"
    )


@pytest.mark.parametrize("decision", sorted(DISPUTED_SOURCES))
def test_counter_matches_specification_on_each_decision(decision: str) -> None:
    _assert_agreement(DISPUTED_SOURCES[decision])


@pytest.mark.parametrize("kind", sorted(ALL_SHAPES))
def test_counter_matches_specification_on_each_construct(kind: str) -> None:
    leaf = StatementNode(LEAF_KIND, "value = 1")
    node = StatementNode(kind, children=(leaf,))
    _assert_agreement(render_function_source((node,)))


@PROPERTY_SETTINGS
@given(body_nodes=any_body_node_lists)
def test_counter_matches_specification_on_generated_functions(
    body_nodes: tuple[StatementNode, ...],
) -> None:
    _assert_agreement(render_function_source(body_nodes))
