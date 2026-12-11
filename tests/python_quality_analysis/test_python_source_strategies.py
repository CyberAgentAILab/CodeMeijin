"""Tests for the generator the property tests depend on.

A strategy that silently produced degenerate input would make every
property built on it pass while checking nothing, so the generator is
verified the same way a spec loader is: against a fixture small enough
to read, plus its own contract that whatever it emits is parseable
Python.
"""

import ast
import doctest

import python_source_strategies
from hypothesis import given
from python_source_strategies import (
    ALL_SHAPES,
    BLOCK_SHAPES,
    PROPERTY_SETTINGS,
    SCOPE_SHAPES,
    StatementNode,
    function_sources,
    render_function_source,
)


def test_module_doctests_pass() -> None:
    results = doctest.testmod(python_source_strategies)
    assert results.failed == 0
    assert results.attempted > 0


def test_renders_a_readable_function() -> None:
    body = (
        StatementNode("leaf", "# a note"),
        StatementNode(
            "with", children=(StatementNode("leaf", "print(value)"),)
        ),
    )
    assert render_function_source(body) == (
        "def generated(condition, items, path, subject):\n"
        "    # a note\n"
        "    with open(path) as handle:\n"
        "        print(value)\n"
        "        value = 1\n"
        "    value = 1\n"
    )


def test_renders_the_two_clause_blocks_with_their_fixed_clauses() -> None:
    body = (
        StatementNode(
            "except", children=(StatementNode("leaf", "print(value)"),)
        ),
    )
    assert render_function_source(body) == (
        "def generated(condition, items, path, subject):\n"
        "    try:\n"
        "        pass\n"
        "    except ValueError:\n"
        "        print(value)\n"
        "        value = 1\n"
        "    value = 1\n"
    )


def test_renders_match_with_its_case_clause() -> None:
    body = (
        StatementNode(
            "match", children=(StatementNode("leaf", "print(value)"),)
        ),
    )
    assert render_function_source(body) == (
        "def generated(condition, items, path, subject):\n"
        "    match subject:\n"
        "        case _:\n"
        "            print(value)\n"
        "            value = 1\n"
        "    value = 1\n"
    )


def test_renders_match_with_a_guarded_case_clause() -> None:
    body = (
        StatementNode(
            "match_guarded", children=(StatementNode("leaf", "print(value)"),)
        ),
    )
    assert render_function_source(body) == (
        "def generated(condition, items, path, subject):\n"
        "    match subject:\n"
        "        case _ if condition:\n"
        "            print(value)\n"
        "            value = 1\n"
        "    value = 1\n"
    )


def test_every_block_shape_is_reachable_from_the_strategy() -> None:
    # The wrap law is parametrized over these names, so a shape missing
    # its rendering would silently drop a construct from every nesting
    # property.
    assert set(BLOCK_SHAPES) == {
        "if",
        "for",
        "while",
        "with",
        "try",
        "except",
        "except_group",
        "match",
        "match_guarded",
        "if_else",
        "elif",
        "else_block",
        "for_else",
        "while_else",
        "try_else",
    }


def test_scope_shapes_are_kept_out_of_the_wrapping_shapes() -> None:
    # A def or a class resets the enclosed depth instead of shifting it,
    # so the wrap law must never be parametrized over these two.
    assert set(SCOPE_SHAPES) == {"nested_def", "nested_class"}
    assert not set(SCOPE_SHAPES) & set(BLOCK_SHAPES)
    assert set(ALL_SHAPES) == set(BLOCK_SHAPES) | set(SCOPE_SHAPES)


@PROPERTY_SETTINGS
@given(source=function_sources)
def test_every_generated_source_is_parseable(source: str) -> None:
    function = ast.parse(source).body[0]
    assert isinstance(function, ast.FunctionDef)
    assert function.body
