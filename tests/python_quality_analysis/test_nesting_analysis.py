"""Public-API tests for compute_nesting_depth in nesting_analysis.py.

Each test embeds the source snippet it exercises so the file reads as
living documentation: open a test, read the snippet, understand the
rule.

The rule under test is SMELL-H2 in the taxonomy: a construct contributes
the facts under which its body is entered, and only to the statements it
encloses.

Coverage:
  - Simple if nesting at depth 1, 2, 3
  - Guard clause — its own body counts; what follows it does not
  - elif chain — each branch adds the earlier negations and its own test
  - Compound tests — every conjunct of an `and`; one for an `or`
  - True else block — counts as nesting
  - for / while — each increments
  - with / try body / finally — do NOT increment (their body always
    runs)
  - except handler and try else — each increments (they run
    conditionally)
  - match — one level for the whole statement, however many cases
  - Comprehensions — do NOT increment
  - Nested function definition — inner nesting not attributed to outer

"""

import ast
import textwrap

from python_quality_analysis.nesting_analysis import compute_nesting_depth


def _func(source: str) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """Parse source and return the first FunctionDef (or
    AsyncFunctionDef) node."""
    function = ast.parse(textwrap.dedent(source)).body[0]
    assert isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
    return function


# ---------------------------------------------------------------------
# Non-function inputs
# ---------------------------------------------------------------------


class TestNonFunctionInput:
    def test_module_node_returns_zero(self) -> None:
        # compute_nesting_depth is only meaningful for function nodes.
        # Any other AST node type returns 0 by contract.
        node = ast.parse("x = 1")  # Module node
        assert compute_nesting_depth(node) == 0

    def test_class_node_returns_zero(self) -> None:
        node = ast.parse("class C:\n    pass").body[0]  # ClassDef node
        assert compute_nesting_depth(node) == 0


# ---------------------------------------------------------------------
# Flat functions (depth 0)
# ---------------------------------------------------------------------


class TestFlatFunction:
    def test_empty_function_is_depth_zero(self) -> None:
        source = """\
            def f():
                pass
        """
        # No control-flow at all → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_assignments_only_is_depth_zero(self) -> None:
        source = """\
            def f(x):
                y = x + 1
                z = y * 2
                return z
        """
        # Only assignments and a return — nothing nests → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_async_function_empty_is_depth_zero(self) -> None:
        source = """\
            async def f():
                pass
        """
        # async def is supported; flat body → depth 0
        assert compute_nesting_depth(_func(source)) == 0


# ---------------------------------------------------------------------
# Simple if nesting
# ---------------------------------------------------------------------


class TestIfNesting:
    def test_single_if_is_depth_one(self) -> None:
        source = """\
            def f(x):
                if x:        # if → 1
                    pass
        """
        # if → 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_nested_if_if_is_depth_two(self) -> None:
        source = """\
            def f(x, y):
                if x:        # if → 1
                    if y:    # if → 2
                        pass
        """
        # if → 1, inner if → 2
        assert compute_nesting_depth(_func(source)) == 2

    def test_three_levels_of_if_is_depth_three(self) -> None:
        source = """\
            def f(x, y, z):
                if x:            # if → 1
                    if y:        # if → 2
                        if z:    # if → 3
                            pass
        """
        # if → 1, if → 2, if → 3
        assert compute_nesting_depth(_func(source)) == 3

    def test_depth_is_maximum_across_all_branches(self) -> None:
        source = """\
            def f(x, y):
                if x:        # if → 1 (body stays at 1)
                    pass
                if x:        # if → 1
                    if y:    # if → 2  ← this branch wins
                        pass
        """
        # Two separate if-statements; the second reaches depth 2 → wins
        assert compute_nesting_depth(_func(source)) == 2


# ---------------------------------------------------------------------
# Guard clauses
# ---------------------------------------------------------------------


class TestGuardClause:
    def test_a_guard_body_sits_at_its_own_level(self) -> None:
        source = """\
            def f(x):
                if x is None:  # the `return` runs under "x is None" → 1
                    return
                return x + 1   # not enclosed by the guard → 0
        """
        assert compute_nesting_depth(_func(source)) == 1

    def test_a_guard_that_raises_behaves_the_same(self) -> None:
        source = """\
            def f(x):
                if x < 0:            # the `raise` runs under "x < 0" → 1
                    raise ValueError
                return x
        """
        assert compute_nesting_depth(_func(source)) == 1

    def test_a_guard_inside_a_loop_counts_from_the_loop(self) -> None:
        source = """\
            def f(items):
                for item in items:   # for → 1
                    if item is None: # the `continue` runs under both → 2
                        continue
                    print(item)      # only the loop encloses this → 1
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_a_guard_that_breaks_behaves_the_same(self) -> None:
        source = """\
            def f(items):
                for item in items:  # for → 1
                    if item == 0:   # the `break` runs under both → 2
                        break
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_if_with_else_is_not_a_guard(self) -> None:
        source = """\
            def f(x):
                # The if and else bodies share the same enclosing condition.
                if x is None:
                    return
                else:
                    pass
        """
        # The if and else bodies are both at depth 1.
        assert compute_nesting_depth(_func(source)) == 1

    def test_if_with_multiple_body_stmts_is_not_a_guard(self) -> None:
        source = """\
            def f(x):
                # Both statements are enclosed by the same condition.
                if x is None:
                    log(x)
                    return
        """
        # Both statements are at depth 1.
        assert compute_nesting_depth(_func(source)) == 1

    def test_a_valued_return_costs_the_same_as_a_bare_one(self) -> None:
        source = """\
            def f(x):
                if x < 0:    # reached under exactly the condition a bare
                    return 0 # `return` would be → 1, not 2
                return x
        """
        assert compute_nesting_depth(_func(source)) == 1

    def test_guards_do_not_accumulate_however_many_are_stacked(self) -> None:
        source = """\
            def f(x, y):
                if x is None:  # 1
                    return
                if y < 0:      # 1 — the first guard does not enclose this
                    raise ValueError
                return x + y   # 0
        """
        # The maximum over the body, not the sum → 1 however many are
        # added.
        assert compute_nesting_depth(_func(source)) == 1


# ---------------------------------------------------------------------
# elif chains
# ---------------------------------------------------------------------


class TestElifChain:
    def test_each_branch_adds_the_earlier_negations_and_its_own_test(
        self,
    ) -> None:
        source = """\
            def f(x):
                if x == 1:      # x == 1 → 1
                    pass
                elif x == 2:    # not x == 1, and x == 2 → 2
                    pass
                elif x == 3:    # two negations, and x == 3 → 3
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 3

    def test_nesting_inside_an_elif_branch_counts_from_that_branch(
        self,
    ) -> None:
        source = """\
            def f(x, y):
                if x == 1:      # 1
                    pass
                elif x == 2:    # 2
                    if y:       # 3
                        pass
        """
        assert compute_nesting_depth(_func(source)) == 3

    def test_a_long_chain_with_nested_ifs_at_the_end(self) -> None:
        source = """\
            def f(x, y, z):
                if x == 1:    # 1
                    pass
                elif x == 2:  # 2
                    pass
                elif x == 3:  # 3
                    if y:     # 4
                        if z: # 5
                            pass
        """
        # The chain is the expensive part, not the two ifs at the end:
        # this is the shape the rule change is meant to make visible.
        assert compute_nesting_depth(_func(source)) == 5


# ---------------------------------------------------------------------
# Compound conditions
#
# A test splits only at `and` and `or`. An `and` hands every conjunct to
# its body; an `or` short-circuits, so the body can rely only on the
# disjunction. The else clause mirrors each, by De Morgan.
# ---------------------------------------------------------------------


class TestCompoundCondition:
    def test_each_conjunct_adds_a_level(self) -> None:
        source = """\
            def f(child):
                if isinstance(child, list) and child:  # both hold inside → 2
                    return child[0]
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_a_longer_conjunction_charges_more(self) -> None:
        source = """\
            def f(a, b, c):
                if a and b and c:  # three facts → 3
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 3

    def test_a_disjunction_charges_one_however_many_disjuncts(self) -> None:
        source = """\
            def f(a, b, c):
                if a or b or c:  # which one fired is unknowable inside → 1
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 1

    def test_the_else_of_a_conjunction_charges_one(self) -> None:
        source = """\
            def f(a, b, c):
                if a and b and c:
                    pass
                else:             # only "not all three held" → 1
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 3

    def test_the_else_of_a_disjunction_gets_both_negations(self) -> None:
        source = """\
            def f(a, b):
                if a or b:  # body → 1
                    pass
                else:       # not a, and not b → 2
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_a_negated_disjunction_splits_on_the_way_in(self) -> None:
        source = """\
            def f(a, b):
                if not (a or b):  # not a, and not b → 2
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_a_comparison_is_one_proposition(self) -> None:
        source = """\
            def f(items):
                if len(items) > 3:  # `>` joins values, not propositions → 1
                    pass
        """
        assert compute_nesting_depth(_func(source)) == 1

    def test_a_conjunction_that_is_returned_charges_nothing(self) -> None:
        source = """\
            def f(a, b, c):
                return a and b and c  # consumed by the return, not held
        """
        assert compute_nesting_depth(_func(source)) == 0

    def test_a_while_test_splits_like_an_if_test(self) -> None:
        source = """\
            def f(queue, active):
                while queue and active:  # 2
                    queue.pop()
        """
        assert compute_nesting_depth(_func(source)) == 2


# ---------------------------------------------------------------------
# True else block
# ---------------------------------------------------------------------


class TestElseBlock:
    def test_true_else_counts_as_nesting(self) -> None:
        source = """\
            def f(x):
                if x:   # if → 1
                    pass
                else:   # else body is also at depth 1
                    pass
        """
        # The if itself is depth 1; the else body is also at depth 1 →
        # depth 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_nested_if_inside_else_adds_level(self) -> None:
        source = """\
            def f(x, y):
                if x:        # if → 1
                    pass
                else:        # "not x" → 1
                    if y:    # and y → 2
                        pass
        """
        # Python compiles `else: if y:` identically to `elif y:`, and
        # the two spellings cost the same because the reader holds the
        # same two facts — which is why nothing here needs to tell them
        # apart.
        assert compute_nesting_depth(_func(source)) == 2


# ---------------------------------------------------------------------
# for loops
# ---------------------------------------------------------------------


class TestForLoop:
    def test_for_loop_is_depth_one(self) -> None:
        source = """\
            def f(items):
                for item in items:  # for → 1
                    pass
        """
        # for → 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_for_inside_for_is_depth_two(self) -> None:
        source = """\
            def f(matrix):
                for row in matrix:   # for → 1
                    for cell in row: # for → 2
                        pass
        """
        # for → 1, inner for → 2
        assert compute_nesting_depth(_func(source)) == 2

    def test_async_for_increments_depth(self) -> None:
        source = """\
            async def f(aiter):
                async for item in aiter:  # async for → 1
                    pass
        """
        # async for counts the same as for → 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_for_else_clause_body_is_at_same_depth_as_loop_body(self) -> None:
        source = """\
            def f(items):
                for item in items:  # for → 1
                    pass
                else:               # else body also at depth 1
                    pass
        """
        # for → 1; the else clause of for is at inner_depth (1) → depth
        # 1
        assert compute_nesting_depth(_func(source)) == 1


# ---------------------------------------------------------------------
# while loops
# ---------------------------------------------------------------------


class TestWhileLoop:
    def test_while_loop_is_depth_one(self) -> None:
        source = """\
            def f():
                while True:  # while → 1
                    pass
        """
        # while → 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_while_inside_if_is_depth_two(self) -> None:
        source = """\
            def f(x):
                if x:            # if → 1
                    while True:  # while → 2
                        pass
        """
        # if → 1, while inside if → 2
        assert compute_nesting_depth(_func(source)) == 2


# ---------------------------------------------------------------------
# with blocks
# ---------------------------------------------------------------------


class TestWithBlock:
    def test_with_block_is_depth_zero(self) -> None:
        source = """\
            def f(path):
                with open(path) as fh:  # nothing decides whether the body runs
                    pass
        """
        # with adds no condition → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_with_inside_for_stays_at_the_loop_depth(self) -> None:
        source = """\
            def f(paths):
                for path in paths:          # for → 1
                    with open(path) as fh:  # transparent
                        pass
        """
        # for → 1; the with adds nothing → 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_statement_inside_a_with_keeps_the_outer_depth(self) -> None:
        source = """\
            def f(path, rows):
                with open(path, "w") as handle:  # transparent
                    for row in rows:             # for → 1
                        if row:                  # if  → 2
                            handle.write(row)
        """
        # the reader needs two facts to reach the write → 2
        assert compute_nesting_depth(_func(source)) == 2

    def test_async_with_does_not_increment_depth(self) -> None:
        source = """\
            async def f(ctx):
                async with ctx as c:  # transparent, like with
                    pass
        """
        # async with is treated the same as with → 0
        assert compute_nesting_depth(_func(source)) == 0


# ---------------------------------------------------------------------
# try — the body and finally are transparent, but a handler is a branch
# ---------------------------------------------------------------------


class TestTryExcept:
    def test_bare_try_except_is_depth_one(self) -> None:
        source = """\
            def f():
                try:               # transparent: the body always runs
                    pass
                except Exception:  # handler → 1: runs only if it raised
                    pass
        """
        # the handler is the only level → depth 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_if_inside_try_body_adds_one(self) -> None:
        source = """\
            def f(x):
                try:               # transparent (depth 0)
                    if x:          # if → 1
                        pass
                except Exception:  # handler → 1, same level as the if
                    pass
        """
        # try is transparent; the if inside it contributes → depth 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_if_inside_except_handler_adds_two(self) -> None:
        source = """\
            def f(x):
                try:
                    pass
                except Exception:  # handler → 1
                    if x:          # if → 2
                        pass
        """
        # "only when it raised" plus "only when x" → depth 2
        assert compute_nesting_depth(_func(source)) == 2

    def test_try_finally_is_transparent(self) -> None:
        source = """\
            def f(x):
                try:
                    pass
                finally:   # transparent: finally always runs
                    if x:  # if → 1
                        pass
        """
        # finally adds nothing; the if inside it → depth 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_try_else_adds_one(self) -> None:
        source = """\
            def f(x):
                try:
                    pass
                except Exception:
                    pass
                else:      # else → 1: runs only when nothing raised
                    if x:  # if → 2
                        pass
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_if_wrapping_try_with_a_handler_reaches_two(self) -> None:
        source = """\
            def f(x):
                if x:                  # if → 1
                    try:               # transparent inside the if
                        pass
                    except Exception:  # handler → 2
                        pass
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_nested_if_inside_try_inside_if(self) -> None:
        source = """\
            def f(x, y):
                if x:              # if → 1
                    try:           # transparent
                        if y:      # if → 2
                            pass
                    # handler → 2, same level as the inner if
                    except Exception:
                        pass
        """
        # if → 1, try transparent, nested if → 2
        assert compute_nesting_depth(_func(source)) == 2


# ---------------------------------------------------------------------
# match/case — each case uses one shared subject
# ---------------------------------------------------------------------


class TestMatchCase:
    def test_bare_match_is_depth_one(self) -> None:
        source = """\
            def f(x):
                match x:           # match → 1 (the cases are alternatives)
                    case 1:
                        pass
                    case _:
                        pass
        """
        # one decision, however many cases → depth 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_extra_cases_do_not_add_levels(self) -> None:
        source = """\
            def f(x):
                match x:           # match → 1
                    case 1:
                        pass
                    case 2:
                        pass
                    case 3:
                        pass
                    case _:
                        pass
        """
        # cases sit beside each other, not inside each other → depth 1
        assert compute_nesting_depth(_func(source)) == 1

    def test_if_inside_case_body_adds_one(self) -> None:
        source = """\
            def f(x, y):
                match x:           # match → 1
                    case 1:
                        if y:      # if → 2
                            pass
        """
        # matched this pattern, and y held → depth 2
        assert compute_nesting_depth(_func(source)) == 2

    def test_deep_nesting_inside_case_body_is_counted(self) -> None:
        source = """\
            def f(command, items, flag):
                match command:             # match → 1
                    case "sync":
                        if flag:           # if → 2
                            for item in items:  # for → 3
                                if item:   # if → 4
                                    pass
        """
        assert compute_nesting_depth(_func(source)) == 4


# ---------------------------------------------------------------------
# Comprehensions — do NOT count (they are expressions, not statements)
# ---------------------------------------------------------------------


class TestComprehensions:
    def test_list_comprehension_is_depth_zero(self) -> None:
        source = """\
            def f(items):
                # for/if inside comprehension: not statements
                return [x for x in items if x]
        """
        # The for/if inside a comprehension are expressions, not nesting
        # stmts → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_dict_comprehension_is_depth_zero(self) -> None:
        source = """\
            def f(items):
                # dict comprehension: not counted
                return {k: v for k, v in items}
        """
        # dict comprehension → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_set_comprehension_is_depth_zero(self) -> None:
        source = """\
            def f(items):
                return {x for x in items}  # set comprehension: not counted
        """
        # set comprehension → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_generator_expression_is_depth_zero(self) -> None:
        source = """\
            def f(items):
                # generator expression: not counted
                return list(x for x in items)
        """
        # generator expression → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_comprehension_inside_real_if_stays_at_one(self) -> None:
        source = """\
            def f(items, flag):
                # The if body contributes one level, including a valued return.
                if flag:
                    # comprehension inside if body
                    return [x for x in items if x]
        """
        # if → 1; the for/if inside the comprehension don't add depth
        assert compute_nesting_depth(_func(source)) == 1


# ---------------------------------------------------------------------
# Nested function definitions
# ---------------------------------------------------------------------


class TestNestedFunction:
    def test_inner_function_nesting_not_attributed_to_outer(self) -> None:
        source = """\
            def outer():
                def inner():
                    if a:    # inner's if — should NOT be attributed to outer
                        if b:
                            pass
        """
        # outer has no control-flow of its own → depth 0
        assert compute_nesting_depth(_func(source)) == 0

    def test_outer_nesting_independent_of_inner(self) -> None:
        source = """\
            def outer(x):
                if x:            # outer's if → 1
                    def inner():
                        # inner's if — should NOT be counted toward outer
                        if x:
                            if x:
                                pass
        """
        # outer has one if → depth 1 (inner's depth-2 nesting is
        # irrelevant)
        assert compute_nesting_depth(_func(source)) == 1

    def test_async_inner_function_nesting_not_attributed_to_outer(
        self,
    ) -> None:
        source = """\
            def outer():
                async def inner():
                    # inner's async for — should NOT count toward outer
                    async for item in aiter:
                        pass
        """
        # outer has no control-flow → depth 0
        assert compute_nesting_depth(_func(source)) == 0


# ---------------------------------------------------------------------
# Mixed / integration scenarios
# ---------------------------------------------------------------------


class TestMixedScenarios:
    def test_guard_then_real_if_is_depth_one(self) -> None:
        source = """\
            def f(x, y):
                if x is None:  # its body is at 1; later statements stay flat
                    return
                if y:          # real if → 1
                    pass
        """
        # Each independent if has a body at depth 1.
        assert compute_nesting_depth(_func(source)) == 1

    def test_realistic_three_level_deep_function(self) -> None:
        source = """\
            def process(data, flag, items):
                if data is None:  # body at 1; later statements stay flat
                    return
                if flag:                # if → 1
                    for item in items:  # for → 2
                        if item:        # if → 3
                            pass
        """
        # guard body → 1; separate if → 1, for → 2, inner if → 3
        assert compute_nesting_depth(_func(source)) == 3

    def test_try_wrapping_for_wrapping_if(self) -> None:
        source = """\
            def f(items, x):
                try:                    # try is transparent
                    for item in items:  # for → 1
                        if x:           # if → 2
                            pass
                except Exception:
                    pass
        """
        # try transparent; for → 1, if → 2
        assert compute_nesting_depth(_func(source)) == 2

    def test_for_with_guard_and_nested_with(self) -> None:
        source = """\
            def f(paths):
                for path in paths:          # for → 1
                    if path is None:        # the `continue` → 2
                        continue
                    with open(path) as fh:  # transparent, still 1
                        pass
        """
        assert compute_nesting_depth(_func(source)) == 2

    def test_elif_chain_with_guard_and_nested_if(self) -> None:
        source = """\
            def f(x, y):
                if x is None:  # the guard's own body → 1
                    return
                if x == 1:     # not enclosed by the guard → 1
                    pass
                elif x == 2:   # 2
                    if y:      # 3
                        pass
        """
        assert compute_nesting_depth(_func(source)) == 3
