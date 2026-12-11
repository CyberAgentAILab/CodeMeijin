"""Analyze control-flow nesting in Python AST functions.

Computes the maximum nesting depth (SMELL-H2), the one measure that
governs loops and conditionals alike. A construct contributes the facts
under which its body is entered, and only to the statements it encloses
— so a guard clause needs no special case, because the lines after it
are not inside it.

The depth this module computes is specified by the reference model in
``spec/nesting_depth.py``, a recursive definition covering every
function. Each function below implements one of its clauses, or part of
one, and
``tests/python_quality_analysis/test_nesting_depth_differential.py``
compares the two. The model is upstream of this code: where they
disagree, it is right. Why it decides as it does is "What counts as a
level" in ``docs/smells/SMELL-H2.md``, which derives its table from
``docs/principles/cognitive_load.md``.
"""

import ast
from collections.abc import Callable


def compute_nesting_depth(node: ast.AST) -> int:
    """Return the maximum control-flow nesting depth inside a single
    function.

    Answers: "how many conditions must a reader hold to reach the
    deepest statement in this function?" Used to detect SMELL-H2.

    This implements ``spec.nesting_depth.depth_of_function``, which
    fixes the depth of every function — which constructs add a level,
    and how the levels of a composition combine. Read the rule there;
    the examples below are anchors for it, not a second statement of it.

    Examples:

    A guard encloses nothing after it, so the statements below it start
    over; if→for→if is what reaches 3:

    >>> import ast
    >>> source = (
    ...     "def process(data, flag, items):\\n"
    ...     "    if data is None:\\n"  # its own body sits at 1
    ...     "        return\\n"
    ...     "    if flag:\\n"          # if → 1, not 2
    ...     "        for item in items:\\n"  # for → 2
    ...     "            if item:\\n"  # if → 3
    ...     "                pass\\n"
    ... )
    >>> compute_nesting_depth(ast.parse(source).body[0])
    3

    A with block adds nothing, because its body always runs:

    >>> compute_nesting_depth(ast.parse(
    ...     "def write_report(path, rows):\\n"
    ...     "    with open(path, 'w') as handle:\\n"  # with → 0
    ...     "        for row in rows:\\n"             # for → 1
    ...     "            if row.visible:\\n"          # if  → 2
    ...     "                handle.write(row.text)\\n"
    ... ).body[0])
    2

    An except handler does add one, because it runs only on failure:

    >>> compute_nesting_depth(ast.parse(
    ...     "def retry_read(path, retry_allowed):\\n"
    ...     "    try:\\n"                        # try body → 0
    ...     "        return open(path).read()\\n"
    ...     "    except OSError:\\n"             # handler  → 1
    ...     "        if retry_allowed:\\n"       # if       → 2
    ...     "            for attempt in range(3):\\n"  # for → 3
    ...     "                print(attempt)\\n"
    ... ).body[0])
    3

    A flat function with only assignments returns 0:

    >>> compute_nesting_depth(
    ...     ast.parse("def f(x):\\n    return x + 1").body[0]
    ... )
    0

    An elif is an else holding an if, so each branch adds the previous
    test's negation and then its own — the third runs under three facts:

    >>> compute_nesting_depth(ast.parse(
    ...     "def f(x):\\n"
    ...     "    if x == 1:\\n"    # if → 1
    ...     "        pass\\n"
    ...     "    elif x == 2:\\n"  # not x == 1, and x == 2 → 2
    ...     "        pass\\n"
    ...     "    elif x == 3:\\n"  # one more negation → 3
    ...     "        pass\\n"
    ... ).body[0])
    3

    A compound test charges what its body can rely on: every conjunct of
    an ``and``, but only the disjunction of an ``or``:

    >>> compute_nesting_depth(ast.parse(
    ...     "def f(child):\\n"
    ...     "    if isinstance(child, list) and child:\\n"
    ...     "        return child[0]\\n"
    ... ).body[0])
    2
    >>> compute_nesting_depth(ast.parse(
    ...     "def f(child):\\n"
    ...     "    if not isinstance(child, list) or not child:\\n"
    ...     "        return None\\n"
    ... ).body[0])
    1

    Non-function nodes return 0:

    >>> compute_nesting_depth(ast.parse("x = 1").body[0])
    0
    """
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return 0
    return _max_nesting_in_body(node.body, current_depth=0)


def _max_nesting_in_body(body: list[ast.stmt], current_depth: int) -> int:
    """Return the maximum nesting depth across all statements in a body
    list.

    Implements ``depth_of_body`` of the SMELL-H2 reference model: the
    maximum, so that sibling statements do not accumulate. current_depth
    acts as the floor the model's ``default`` supplies — an empty body,
    or one with no nesting nodes, returns current_depth unchanged.
    """
    max_depth = current_depth
    for statement in body:
        max_depth = max(
            max_depth, _max_nesting_in_stmt(statement, current_depth)
        )
    return max_depth


def _max_nesting_in_bodies(bodies: list[list[ast.stmt]], depth: int) -> int:
    """Deepest nesting across sibling bodies that are all entered at
    depth.

    Implements ``depth_of_clause`` of the SMELL-H2 reference model over
    several clauses at once: an empty body is skipped rather than
    floored at ``depth``, which is the model's convention that a clause
    nobody wrote claims no depth.
    """
    entered = (_max_nesting_in_body(body, depth) for body in bodies if body)
    return max(entered, default=0)


def _max_nesting_in_try(
    statement: ast.Try | ast.TryStar, current_depth: int
) -> int:
    """Depth of a try statement: only its conditional clauses add a
    level.

    Implements ``depth_of_try`` of the SMELL-H2 reference model. The try
    body and the finally body always run, so they stay at current_depth;
    each except handler and the else are entered one deeper.
    """
    conditional = [handler.body for handler in statement.handlers]
    conditional.append(statement.orelse)
    unconditional = [statement.body, statement.finalbody]
    return max(
        _max_nesting_in_bodies(unconditional, current_depth),
        _max_nesting_in_bodies(conditional, current_depth + 1),
        current_depth,
    )


def _max_nesting_in_match(statement: ast.Match, current_depth: int) -> int:
    """Depth of a match: one level per case, plus the conjuncts of any
    guard.

    Implements ``depth_of_match`` of the SMELL-H2 reference model: every
    case body is entered at the match's single level, not inside its
    neighbours.
    """
    entered = [
        _max_nesting_in_bodies(
            [case.body], current_depth + _facts_entering_case(case)
        )
        for case in statement.cases
    ]
    return max([*entered, current_depth])


def _facts_entering_case(case: ast.match_case) -> int:
    """Facts a case body is entered under: the pattern, plus any guard.

    Implements ``facts_entering_case`` of the SMELL-H2 reference model.
    A pattern charges one however elaborate it is; a guard is an
    arbitrary predicate on the bound names, so it charges its conjuncts.
    """
    if case.guard is None:
        return 1
    return 1 + _conjuncts(case.guard, False)


def _max_nesting_in_conditional(statement: ast.If, current_depth: int) -> int:
    """Depth of an if: each side entered under its own conjuncts.

    Implements ``depth_of_conditional`` of the SMELL-H2 reference model.
    An elif is an else holding one if, so it pays for the first test's
    negation and then for its own.
    """
    body_depth = current_depth + _conjuncts(statement.test, False)
    orelse_depth = current_depth + _conjuncts(statement.test, True)
    return max(
        _max_nesting_in_body(statement.body, body_depth),
        _max_nesting_in_bodies([statement.orelse], orelse_depth),
    )


def _max_nesting_in_while(statement: ast.While, current_depth: int) -> int:
    """Depth of a while: its test's conjuncts, and one level for its
    else.

    Implements ``depth_of_while`` of the SMELL-H2 reference model. The
    else runs on "the loop ended without break", one fact whatever the
    test holds.
    """
    body_depth = current_depth + _conjuncts(statement.test, False)
    return max(
        _max_nesting_in_body(statement.body, body_depth),
        _max_nesting_in_bodies([statement.orelse], current_depth + 1),
    )


def _max_nesting_in_loop(
    statement: ast.For | ast.AsyncFor, current_depth: int
) -> int:
    """Depth of a for loop: one level for its body and for its else.

    Implements ``depth_of_loop`` of the SMELL-H2 reference model. A for
    has an iterable rather than a test, so there is nothing to split.
    """
    inner_depth = current_depth + 1
    return max(
        _max_nesting_in_body(statement.body, inner_depth),
        _max_nesting_in_bodies([statement.orelse], inner_depth),
    )


def _incoming_depth(statement: ast.stmt, current_depth: int) -> int:
    """Return current_depth unchanged, for a statement that encloses
    nothing.

    Serves two clauses of the SMELL-H2 reference model. A nested def or
    class resumes the incoming depth, because its body runs when *it* is
    called rather than under the conditions surrounding the def, and its
    own statements are measured from 0 by their own
    ``compute_nesting_depth`` call. Anything the model does not name —
    every expression included — resumes it for the plainer reason that
    it encloses no line at all.
    """
    return current_depth


def _transparent_body_depth(
    statement: ast.With | ast.AsyncWith, current_depth: int
) -> int:
    """Depth of a with statement: its body is entered at current_depth.

    Implements ``depth_of_statement``'s transparent clause of the
    SMELL-H2 reference model. A with body always runs, so the reader
    holds no extra fact to reach it.
    """
    return _max_nesting_in_body(statement.body, current_depth)


# Keyed on the exact node type rather than matched in sequence: the
# twelve mappings are mutually exclusive, so nothing here is
# order-dependent, and a dict says that where an if-chain would leave a
# reader checking.
_DEPTH_BY_STATEMENT_TYPE: dict[type[ast.stmt], Callable[..., int]] = {
    ast.FunctionDef: _incoming_depth,
    ast.AsyncFunctionDef: _incoming_depth,
    ast.ClassDef: _incoming_depth,
    ast.With: _transparent_body_depth,
    ast.AsyncWith: _transparent_body_depth,
    ast.Try: _max_nesting_in_try,
    ast.TryStar: _max_nesting_in_try,
    ast.Match: _max_nesting_in_match,
    ast.If: _max_nesting_in_conditional,
    ast.While: _max_nesting_in_while,
    ast.For: _max_nesting_in_loop,
    ast.AsyncFor: _max_nesting_in_loop,
}


def _max_nesting_in_stmt(statement: ast.stmt, current_depth: int) -> int:
    """Return the maximum nesting depth introduced by a single
    statement.

    Implements ``depth_of_statement`` of the SMELL-H2 reference model.
    Every kind the model names has an entry in
    ``_DEPTH_BY_STATEMENT_TYPE``; everything else — every expression
    included — returns current_depth unchanged.
    """
    handler = _DEPTH_BY_STATEMENT_TYPE.get(type(statement), _incoming_depth)
    return handler(statement, current_depth)


def _conjuncts(test: ast.expr, negated: bool) -> int:
    """Count the facts a reader can rely on inside the branch a test
    guards.

    Implements ``conjuncts`` of the SMELL-H2 reference model. negated
    asks for the failing side instead — the count for the else. Negation
    is pushed through ``not`` so De Morgan is applied in one place: an
    ``and`` splits on the way in, an ``or`` on the way out, because only
    what survives short-circuiting can be relied upon.

    Example:
        >>> import ast
        >>> def _test(src): return ast.parse(src).body[0].value

        An ``and`` gives every conjunct to its body:

        >>> _conjuncts(_test("first and second and third"), False)
        3

        An ``or`` gives its body only the disjunction, and its else both
        negations:

        >>> _conjuncts(_test("first or second"), False)
        1
        >>> _conjuncts(_test("first or second"), True)
        2

        Only ``and`` and ``or`` split a test; every other operator joins
        values into one proposition:

        >>> _conjuncts(_test("len(items) > 3"), False)
        1
    """
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return _conjuncts(test.operand, not negated)
    if not isinstance(test, ast.BoolOp):
        return 1
    if isinstance(test.op, ast.And) == negated:
        return 1
    return sum(_conjuncts(value, negated) for value in test.values)
