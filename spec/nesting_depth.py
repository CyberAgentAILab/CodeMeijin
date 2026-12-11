"""SMELL-H2: the control-flow nesting depth of an arbitrary Python
function.

This module is the normative rule. ``docs/principles/cognitive_load.md``
names what each construct contributes — a small finite set — but a
function is a *composition* of constructs, and that domain is unbounded:
a finite set of examples is satisfied by infinitely many counting rules,
including wrong ones. The recursive definition below fixes the depth of
every function.

``python_quality_analysis.nesting_analysis.compute_nesting_depth`` is
the implementation of this definition, and
``tests/python_quality_analysis/test_nesting_depth_differential.py``
compares the two over generated functions. Where they disagree, this
module is right.

A function violates SMELL-H2 when ``depth_of_function`` returns 3 or
more.

Every clause follows from one definition, stated in
``docs/principles/cognitive_load.md``: the cost of a line is the number
of *facts* you must hold to know that line runs; facts come only from
constructs that **enclose** the line, and each contributes the
*conjuncts* of the condition under which its body is entered. Composing
that over a whole function is this module: ask it of every statement,
and keep the worst answer.

Two rules that a stipulated table would have to state separately are
absent here, because enclosure already implies them. Sibling statements
take the maximum rather than the sum, and a guard clause needs no
exemption: the lines after an ``if`` are not inside it, so it
contributes nothing to them.
"""

import ast


def conjuncts(test: ast.expr, negated: bool) -> int:
    """Return the facts a reader can rely on inside the branch it
    guards.

    ``negated`` asks for the failing side instead: the count for the
    ``else``. Negation is pushed through ``not`` so that De Morgan is
    applied in one place — an ``and`` splits on the way in and an ``or``
    splits on the way out, because only what survives short-circuiting
    can be relied upon.

    A test splits only at ``and`` and ``or``, the sole operators joining
    *propositions*; every other operator joins values into one
    proposition.

    >>> body = False
    >>> conjuncts(ast.parse("ready").body[0].value, body)
    1
    >>> conjuncts(ast.parse("len(items) > 3").body[0].value, body)
    1
    >>> conjuncts(
    ...     ast.parse("first and second and third").body[0].value, body)
    3
    >>> conjuncts(ast.parse("first or second").body[0].value, body)
    1

    The failing side is the mirror image:

    >>> orelse = True
    >>> both = ast.parse("first and second and third").body[0].value
    >>> conjuncts(both, orelse)
    1
    >>> conjuncts(ast.parse("first or second").body[0].value, orelse)
    2

    ``not`` flips which side splits, rather than counting as a fact of
    its own:

    >>> conjuncts(
    ...     ast.parse("not (first or second)").body[0].value, body)
    2
    """
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return conjuncts(test.operand, not negated)
    if not isinstance(test, ast.BoolOp):
        return 1
    if isinstance(test.op, ast.And) == negated:
        return 1
    return sum(conjuncts(value, negated) for value in test.values)


def depth_of_source(source: str) -> int:
    """Return the depth of the single function defined in source.

    A convenience for stating anchors; the rule itself is
    ``depth_of_function``.

    >>> depth_of_source(
    ...     "def add(left, right):\\n    return left + right\\n")
    0
    """
    return depth_of_function(ast.parse(source).body[0])


def depth_of_function(node: ast.stmt) -> int:
    """Return the depth reported for one definition; every other node
    reports 0.

    Reporting 0 for a non-function node is a convention: SMELL-H2 bounds
    what one *function* asks a reader to hold at once, so a module body
    — however deeply nested — is not measured.

    >>> depth_of_function(
    ...     ast.parse("if a:\\n    if b:\\n        pass\\n").body[0])
    0
    """
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return 0
    return depth_of_body(node.body, 0)


def depth_of_body(body: list[ast.stmt], entry_depth: int) -> int:
    """Return the deepest of the statements in a body entered at
    entry_depth.

    The maximum, not the sum: reading the second `if` in a row does not
    require holding the first one's condition, because the first does
    not enclose the second.

    >>> depth_of_source(
    ...     "def notify(sender, recipient):\\n"
    ...     "    if sender:\\n"
    ...     "        send(sender)\\n"
    ...     "    if recipient:\\n"
    ...     "        send(recipient)\\n"
    ... )
    1

    The same reason makes a run of guard clauses flat, with no rule of
    its own. Each guard's own body costs one, and nothing after it is
    enclosed:

    >>> depth_of_source(
    ...     "def parse_port(raw):\\n"
    ...     "    if raw is None:\\n"
    ...     "        return 0\\n"
    ...     "    if not raw.isdigit():\\n"
    ...     "        return 0\\n"
    ...     "    return int(raw)\\n"
    ... )
    1
    """
    return max(
        (depth_of_statement(statement, entry_depth) for statement in body),
        default=entry_depth,
    )


def depth_of_clause(clause_body: list[ast.stmt], entry_depth: int) -> int:
    """Return the depth of an optional clause, or 0 when nobody wrote
    one.

    A convention: ``depth_of_body`` floors at the depth it was entered,
    which would let a `try` with no `else` report the `else`'s level.
    Returning 0 keeps the reported depth to one some statement actually
    occupies.

    >>> depth_of_source(
    ...     "def read_once(path):\\n"
    ...     "    try:\\n"
    ...     "        return open(path).read()\\n"
    ...     "    finally:\\n"
    ...     "        log('done')\\n"
    ... )
    0
    """
    if not clause_body:
        return 0
    return depth_of_body(clause_body, entry_depth)


def depth_of_statement(statement: ast.stmt, entry_depth: int) -> int:
    """Return the deepest point reachable through one statement at
    entry_depth.

    A nested def or class resumes the incoming depth: its body runs when
    *it* is called, not under the conditions enclosing the def, and its
    own statements are measured from 0 by their own
    ``depth_of_function`` call. Anything this definition does not name —
    every expression included — adds nothing.

    >>> nested = (
    ...     "def outer(items):\\n"
    ...     "    if items:\\n"
    ...     "        for item in items:\\n"
    ...     "            def inner(value):\\n"
    ...     "                if value:\\n"
    ...     "                    for part in value:\\n"
    ...     "                        pass\\n"
    ... )
    >>> outer = ast.parse(nested).body[0]
    >>> depth_of_function(outer)
    2
    >>> depth_of_function(outer.body[0].body[0].body[0])
    2
    """
    match statement:
        case ast.FunctionDef() | ast.AsyncFunctionDef() | ast.ClassDef():
            return entry_depth
        case ast.With() | ast.AsyncWith():
            return depth_of_body(statement.body, entry_depth)
        case ast.Try() | ast.TryStar():
            return depth_of_try(statement, entry_depth)
        case ast.Match():
            return depth_of_match(statement, entry_depth)
        case ast.If():
            return depth_of_conditional(statement, entry_depth)
        case ast.While():
            return depth_of_while(statement, entry_depth)
        case ast.For() | ast.AsyncFor():
            return depth_of_loop(statement, entry_depth)
        case _:
            return entry_depth


def depth_of_try(statement: ast.Try | ast.TryStar, entry_depth: int) -> int:
    """Return the depth of a try statement.

    The try and finally bodies always run, so they stay at entry_depth.
    Each handler runs only on "that exception was raised" and the else
    only on "none was", so both are entered one deeper.

    >>> depth_of_source(
    ...     "def retry_read(path, retry_allowed):\\n"
    ...     "    try:\\n"
    ...     "        return open(path).read()\\n"
    ...     "    except OSError:\\n"
    ...     "        if retry_allowed:\\n"
    ...     "            for attempt in range(3):\\n"
    ...     "                print(attempt)\\n"
    ... )
    3
    """
    inner_depth = entry_depth + 1
    conditional_bodies = [handler.body for handler in statement.handlers]
    conditional_bodies.append(statement.orelse)
    return max(
        depth_of_body(statement.body, entry_depth),
        depth_of_body(statement.finalbody, entry_depth),
        *(depth_of_clause(body, inner_depth) for body in conditional_bodies),
    )


def facts_entering_case(case: ast.match_case) -> int:
    """Return the facts a case body is entered under: pattern plus
    guard.

    A pattern charges 1 however elaborate it is — the reader holds "the
    subject looks like this" and compares shapes. A guard is not part of
    the shape but an arbitrary predicate on the names the pattern bound,
    so it charges its conjuncts, exactly as an `if` test would.

    >>> plain, guarded = ast.parse(
    ...     "match command:\\n"
    ...     "    case 'send':\\n"
    ...     "        pass\\n"
    ...     "    case str() if verbose and retries:\\n"
    ...     "        pass\\n"
    ... ).body[0].cases
    >>> facts_entering_case(plain)
    1
    >>> facts_entering_case(guarded)
    3
    """
    if case.guard is None:
        return 1
    return 1 + conjuncts(case.guard, False)


def depth_of_match(statement: ast.Match, entry_depth: int) -> int:
    """Return the depth of a match: one level per case, plus any case
    guard.

    The cases are alternatives tested against one shared subject, not
    nested inside one another, so a case body is entered at the match's
    single level however many cases precede it. This is a stated
    approximation — a pattern that is a superset of an earlier one does
    oblige the reader to hold the earlier negations, and this
    undercharges there.

    >>> depth_of_source(
    ...     "def route(command, payload):\\n"
    ...     "    match command:\\n"
    ...     "        case 'send':\\n"
    ...     "            if payload:\\n"
    ...     "                pass\\n"
    ...     "        case _:\\n"
    ...     "            if payload:\\n"
    ...     "                pass\\n"
    ... )
    2

    A guard is charged on top of the pattern it qualifies:

    >>> depth_of_source(
    ...     "def route(command, verbose, retries):\\n"
    ...     "    match command:\\n"
    ...     "        case str() if verbose and retries:\\n"
    ...     "            log(command)\\n"
    ... )
    3
    """
    return max(
        entry_depth,
        *(
            depth_of_clause(case.body, entry_depth + facts_entering_case(case))
            for case in statement.cases
        ),
    )


def depth_of_conditional(statement: ast.If, entry_depth: int) -> int:
    """Return the depth of an if, whose two sides are charged
    separately.

    The body is entered under the conjuncts of the test, the `else`
    under the conjuncts of its negation. An `elif` is an `else` whose
    whole body is one `if`, so it pays for both: the negation of the
    first test, then its own.

    >>> depth_of_source(
    ...     "def classify(first, second, third):\\n"
    ...     "    if first:\\n"
    ...     "        pass\\n"
    ...     "    elif second:\\n"
    ...     "        pass\\n"
    ...     "    elif third:\\n"
    ...     "        pass\\n"
    ... )
    3

    Every conjunct of an `and` is available inside the body, so each is
    charged; an `or` short-circuits, so only the disjunction is:

    >>> depth_of_source(
    ...     "def use(child):\\n"
    ...     "    if isinstance(child, list) and child:\\n"
    ...     "        return child[0]\\n"
    ... )
    2
    >>> depth_of_source(
    ...     "def skip(child):\\n"
    ...     "    if not isinstance(child, list) or not child:\\n"
    ...     "        return None\\n"
    ... )
    1

    The `else` mirrors it, by De Morgan — the failing side of an `or`
    gives both negations:

    >>> depth_of_source(
    ...     "def use(child):\\n"
    ...     "    if not isinstance(child, list) or not child:\\n"
    ...     "        return None\\n"
    ...     "    else:\\n"
    ...     "        return child[0]\\n"
    ... )
    2
    """
    body_depth = entry_depth + conjuncts(statement.test, False)
    orelse_depth = entry_depth + conjuncts(statement.test, True)
    return max(
        depth_of_body(statement.body, body_depth),
        depth_of_clause(statement.orelse, orelse_depth),
    )


def depth_of_while(statement: ast.While, entry_depth: int) -> int:
    """Return the depth of a while: its test's conjuncts, and one for
    its else.

    The else runs on "the loop ended without break" — one fact,
    unrelated to how many conjuncts the test has.

    >>> depth_of_source(
    ...     "def drain(queue, active):\\n"
    ...     "    while queue and active:\\n"
    ...     "        queue.pop()\\n"
    ... )
    2
    >>> depth_of_source(
    ...     "def drain(queue, active):\\n"
    ...     "    while queue and active:\\n"
    ...     "        queue.pop()\\n"
    ...     "    else:\\n"
    ...     "        log('drained')\\n"
    ... )
    2
    """
    body_depth = entry_depth + conjuncts(statement.test, False)
    return max(
        depth_of_body(statement.body, body_depth),
        depth_of_clause(statement.orelse, entry_depth + 1),
    )


def depth_of_loop(statement: ast.For | ast.AsyncFor, entry_depth: int) -> int:
    """Return the depth of a for loop: one level for the body and for
    the else.

    A for has an iterable rather than a test, so there is nothing to
    split. The body is entered on one fact — "the iterable yielded
    another element, and it is this one" — and the else on "the loop
    ended without break".

    >>> depth_of_source(
    ...     "def first_active(customers):\\n"
    ...     "    for customer in customers:\\n"
    ...     "        if not customer.active:\\n"
    ...     "            continue\\n"
    ...     "        return customer\\n"
    ... )
    2
    """
    inner_depth = entry_depth + 1
    return max(
        depth_of_body(statement.body, inner_depth),
        depth_of_clause(statement.orelse, inner_depth),
    )
