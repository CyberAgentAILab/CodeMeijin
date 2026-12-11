"""Behavioral tests for the internal traversal functions in
nesting_analysis.py.

These tests exist to document what each function does in isolation, to
make refactoring safe. They test private functions directly.

Call structure:
    _max_nesting_in_body  <-->  _max_nesting_in_stmt
                                        |
                        +---------------+----------------+
                        v               v                v
             _max_nesting_in_try  _max_nesting_in_match
             _max_nesting_in_*
                        |               |                |
                        +---------------+----------------+
                                        v
                    _max_nesting_in_bodies / _max_nesting_in_body

The rule they implement is SMELL-H2 in the taxonomy: a construct
contributes the facts under which its body is entered, and only to the
statements it encloses.
"""

import ast
import textwrap

from python_quality_analysis.nesting_analysis import (
    _max_nesting_in_bodies,
    _max_nesting_in_body,
    _max_nesting_in_match,
    _max_nesting_in_stmt,
    _max_nesting_in_try,
)


def _body(source: str) -> list[ast.stmt]:
    """Return the body of the first function definition in source."""
    function = ast.parse(textwrap.dedent(source)).body[0]
    assert isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
    return function.body


def _stmt(source: str) -> ast.stmt:
    """Return the first statement of the first function definition in
    source."""
    return _body(source)[0]


def _try_stmt(source: str) -> ast.Try:
    """Return the first statement, asserting it is a try statement."""
    statement = _stmt(source)
    assert isinstance(statement, ast.Try)
    return statement


def _match_stmt(source: str) -> ast.Match:
    """Return the first statement, asserting it is a match statement."""
    statement = _stmt(source)
    assert isinstance(statement, ast.Match)
    return statement


# ----------------------------------------------------------------------
# _max_nesting_in_body
#
# Scans a flat list of statements and returns the highest depth found.
# current_depth acts as a floor: even with no nesting nodes it returns
# at least current_depth.
# ----------------------------------------------------------------------


class TestMaxNestingInBody:
    def test_empty_body_returns_current_depth(self) -> None:
        # No statements to inspect — floor is all we get.
        assert _max_nesting_in_body([], current_depth=0) == 0
        assert _max_nesting_in_body([], current_depth=3) == 3

    def test_non_nesting_statement_returns_current_depth(self) -> None:
        body = _body("def f():\n    x = 1\n")
        assert _max_nesting_in_body(body, current_depth=0) == 0

    def test_current_depth_is_the_floor(self) -> None:
        # Even with a non-nesting statement, current_depth is preserved.
        body = _body("def f():\n    x = 1\n")
        assert _max_nesting_in_body(body, current_depth=2) == 2

    def test_single_if_adds_one_to_current_depth(self) -> None:
        body = _body("def f(x):\n    if x:\n        pass\n")
        assert _max_nesting_in_body(body, current_depth=0) == 1
        assert _max_nesting_in_body(body, current_depth=1) == 2

    def test_returns_max_across_sibling_statements(self) -> None:
        # Two siblings: a plain assignment and a nested if-in-if.
        # The deeper one wins.
        body = _body("""\
            def f(x, y):
                x = 1
                if x:
                    if y:
                        pass
        """)
        assert _max_nesting_in_body(body, current_depth=0) == 2

    def test_earlier_deeper_statement_wins_over_later_shallower(self) -> None:
        body = _body("""\
            def f(x, y):
                if x:
                    if y:
                        pass
                if x:
                    pass
        """)
        assert _max_nesting_in_body(body, current_depth=0) == 2


# ----------------------------------------------------------------------
# _max_nesting_in_bodies
#
# Takes sibling bodies that are all entered at the same depth. An absent
# clause (an empty body list) must contribute nothing, so that a try
# without an else does not claim the level an else would have occupied.
# ----------------------------------------------------------------------


class TestMaxNestingInBodies:
    def test_no_bodies_contribute_nothing(self) -> None:
        assert _max_nesting_in_bodies([], depth=2) == 0

    def test_empty_body_is_skipped_rather_than_claiming_the_depth(
        self,
    ) -> None:
        assert _max_nesting_in_bodies([[]], depth=2) == 0

    def test_present_body_is_entered_at_the_given_depth(self) -> None:
        flat_body = _body("def f():\n    x = 1\n")
        assert _max_nesting_in_bodies([flat_body], depth=2) == 2

    def test_returns_the_deepest_body(self) -> None:
        shallow = _body("def f():\n    x = 1\n")
        deep = _body(
            "def f(x, y):\n    if x:\n        if y:\n            pass\n"
        )
        assert _max_nesting_in_bodies([shallow, deep], depth=1) == 3


# ----------------------------------------------------------------------
# _max_nesting_in_try
#
# The try body and finally body always run, so they add no level. An
# except handler and the try's else run only under a condition, so each
# adds one.
# ----------------------------------------------------------------------


class TestMaxNestingInTry:
    def test_except_handler_is_a_level_even_when_empty(self) -> None:
        statement = _try_stmt("""\
            def f():
                try:
                    pass
                except ValueError:
                    pass
        """)
        assert _max_nesting_in_try(statement, current_depth=0) == 1

    def test_try_body_is_transparent(self) -> None:
        # The if inside the try body is the only level; the try adds
        # none.
        statement = _try_stmt("""\
            def f(x):
                try:
                    if x:
                        pass
                except ValueError:
                    pass
        """)
        assert _max_nesting_in_try(statement, current_depth=0) == 1

    def test_except_handler_adds_one_level(self) -> None:
        statement = _try_stmt("""\
            def f(x):
                try:
                    pass
                except ValueError:
                    if x:
                        pass
        """)
        assert _max_nesting_in_try(statement, current_depth=0) == 2

    def test_try_else_adds_one_level(self) -> None:
        statement = _try_stmt("""\
            def f(x):
                try:
                    pass
                except ValueError:
                    pass
                else:
                    if x:
                        pass
        """)
        assert _max_nesting_in_try(statement, current_depth=0) == 2

    def test_finally_body_is_transparent(self) -> None:
        statement = _try_stmt("""\
            def f(x):
                try:
                    pass
                finally:
                    if x:
                        pass
        """)
        assert _max_nesting_in_try(statement, current_depth=0) == 1

    def test_try_finally_without_handlers_adds_no_level(self) -> None:
        statement = _try_stmt("""\
            def f():
                try:
                    pass
                finally:
                    pass
        """)
        assert _max_nesting_in_try(statement, current_depth=2) == 2


# ----------------------------------------------------------------------
# _max_nesting_in_match
#
# The cases are alternatives tested against one shared subject, so each
# case body is entered at the match's single level however many cases
# precede it. A case guard is charged on top, because it is not part of
# the pattern.
# ----------------------------------------------------------------------


class TestMaxNestingInMatch:
    def test_match_is_one_level(self) -> None:
        statement = _match_stmt("""\
            def f(command):
                match command:
                    case "start":
                        pass
                    case _:
                        pass
        """)
        assert _max_nesting_in_match(statement, current_depth=0) == 1

    def test_extra_cases_do_not_add_levels(self) -> None:
        statement = _match_stmt("""\
            def f(command):
                match command:
                    case "start":
                        pass
                    case "stop":
                        pass
                    case "pause":
                        pass
                    case _:
                        pass
        """)
        assert _max_nesting_in_match(statement, current_depth=0) == 1

    def test_nesting_inside_a_case_body_counts_from_the_match_level(
        self,
    ) -> None:
        statement = _match_stmt("""\
            def f(command, verbose):
                match command:
                    case "start":
                        if verbose:
                            pass
        """)
        assert _max_nesting_in_match(statement, current_depth=0) == 2

    def test_a_case_guard_is_charged_on_top_of_its_pattern(self) -> None:
        # The guard is an arbitrary predicate on the bound names, not
        # part of the shape the pattern matches, so it charges its own
        # conjuncts.
        statement = _match_stmt("""\
            def f(command, verbose):
                match command:
                    case str() if verbose:
                        pass
        """)
        assert _max_nesting_in_match(statement, current_depth=0) == 2

    def test_a_compound_case_guard_charges_every_conjunct(self) -> None:
        statement = _match_stmt("""\
            def f(command, verbose, retries):
                match command:
                    case str() if verbose and retries:
                        pass
        """)
        assert _max_nesting_in_match(statement, current_depth=0) == 3

    def test_a_guard_does_not_leak_onto_a_neighbouring_case(self) -> None:
        # The unguarded case has to drive the maximum for this to test
        # anything. With both cases at 2 the assertion holds either way,
        # so a guard charged to every case rather than only the one
        # carrying it would go unnoticed; nesting the unguarded case
        # deeper makes that mistake show up as 4.
        statement = _match_stmt("""\
            def f(command, verbose, retries):
                match command:
                    case str() if verbose:
                        pass
                    case _:
                        if retries:
                            if verbose:
                                pass
        """)
        assert _max_nesting_in_match(statement, current_depth=0) == 3

    def test_increments_relative_to_current_depth(self) -> None:
        statement = _match_stmt("""\
            def f(command):
                match command:
                    case _:
                        pass
        """)
        assert _max_nesting_in_match(statement, current_depth=2) == 3


# ----------------------------------------------------------------------
# _max_nesting_in_stmt
#
# The classifier: decides whether a statement adds to nesting depth or
# not.
#   - Own scope (def/class)     → returns current_depth; measured
#     separately
#   - Always-run wrapper (with) → walks the body at current_depth
#   - try / match               → delegates to the clause-aware helpers
#   - Not a branch (assignment) → returns current_depth
#   - if / while                → enters each side by its test's
#     conjuncts
#   - for                       → increments by 1, recurses
# ----------------------------------------------------------------------


class TestMaxNestingInStmt:
    def test_assignment_does_not_increment_depth(self) -> None:
        stmt = _stmt("def f():\n    x = 1\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 0

    def test_if_increments_depth_by_one(self) -> None:
        stmt = _stmt("def f(x):\n    if x:\n        pass\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_for_loop_increments_depth_by_one(self) -> None:
        stmt = _stmt("def f(items):\n    for item in items:\n        pass\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_while_loop_increments_depth_by_one(self) -> None:
        stmt = _stmt("def f():\n    while True:\n        pass\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_with_block_does_not_increment_depth(self) -> None:
        # Nothing decides whether the body runs, so it adds no
        # condition.
        stmt = _stmt('def f():\n    with open("f") as fh:\n        pass\n')
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 0

    def test_statement_inside_a_with_block_keeps_the_outer_depth(self) -> None:
        stmt = _stmt("""\
            def f(x):
                with open("f") as fh:
                    if x:
                        pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_async_with_does_not_increment_depth(self) -> None:
        stmt = _stmt("""\
            async def f(session):
                async with session as connection:
                    pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 0

    def test_increments_relative_to_current_depth(self) -> None:
        # Called at depth 2 (already inside two outer nesting nodes).
        stmt = _stmt("def f(x):\n    if x:\n        pass\n")
        assert _max_nesting_in_stmt(stmt, current_depth=2) == 3

    def test_a_guard_body_occupies_a_level_of_its_own(self) -> None:
        # The `return` runs under "x is None", so it is held like any
        # body.
        stmt = _stmt("def f(x):\n    if x is None:\n        return\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_a_valued_return_costs_the_same_as_a_bare_one(self) -> None:
        # Both are reached under exactly the same condition.
        bare = _stmt("def f(x):\n    if x is None:\n        return\n")
        valued = _stmt("def f(x):\n    if x is None:\n        return 0\n")
        assert _max_nesting_in_stmt(bare, current_depth=0) == 1
        assert _max_nesting_in_stmt(valued, current_depth=0) == 1

    def test_a_guard_increments_relative_to_current_depth(self) -> None:
        stmt = _stmt("def f(x):\n    if x is None:\n        return\n")
        assert _max_nesting_in_stmt(stmt, current_depth=2) == 3

    def test_each_conjunct_of_a_test_adds_a_level(self) -> None:
        stmt = _stmt("def f(x, y):\n    if x and y:\n        pass\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 2

    def test_a_disjunction_adds_one_level_only(self) -> None:
        # `or` short-circuits, so the body cannot rely on either side
        # alone.
        stmt = _stmt("def f(x, y):\n    if x or y:\n        pass\n")
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_the_else_of_a_disjunction_gets_both_negations(self) -> None:
        stmt = _stmt("""\
            def f(x, y):
                if x or y:
                    pass
                else:
                    pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 2

    def test_except_handler_increments_depth(self) -> None:
        stmt = _stmt("""\
            def f():
                try:
                    pass
                except ValueError:
                    pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_match_increments_depth(self) -> None:
        stmt = _stmt("""\
            def f(command):
                match command:
                    case _:
                        pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 1

    def test_function_def_does_not_increment_depth(self) -> None:
        stmt = _stmt("""\
            def outer():
                def inner():
                    if a:
                        pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 0

    def test_class_def_does_not_increment_depth(self) -> None:
        stmt = _stmt("""\
            def outer():
                class Inner:
                    def method(self, x):
                        if x:
                            pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 0

    def test_async_function_def_does_not_increment_depth(self) -> None:
        stmt = _stmt("""\
            def outer():
                async def inner():
                    async for item in aiter:
                        pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 0

    def test_each_elif_adds_the_earlier_negation_and_its_own_test(
        self,
    ) -> None:
        # Reaching the third branch means holding two failed tests plus
        # the one that held.
        stmt = _stmt("""\
            def f(x):
                if x == 1:
                    pass
                elif x == 2:
                    pass
                elif x == 3:
                    pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 3

    def test_nesting_inside_an_elif_branch_counts_from_that_branch(
        self,
    ) -> None:
        stmt = _stmt("""\
            def f(x, y):
                if x == 1:
                    pass
                elif x == 2:
                    if y:
                        pass
        """)
        assert _max_nesting_in_stmt(stmt, current_depth=0) == 3
