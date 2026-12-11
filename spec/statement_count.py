"""SMELL-C1: the number of steps a Python function asks a reader to
hold.

This module is the normative rule. ``docs/principles/cognitive_load.md``
supplies the question it answers — Q-read, *what must I hold to
understand this function?* — names its unit, a **step**, and fixes its
aggregation as the **sum** over the body. That settles what one addend
is, but a function is a *composition* of statements: a finite table of
constructs is satisfied by infinitely many counting rules, including
wrong ones. The recursive definition below fixes the count of every
function.

A function violates SMELL-C1 when ``count_of_function`` reports more
than 10. ``count_of_module`` applies the same rule to a whole file: the
recursion needs a top-level entry point, and a module's own body is
where the nested-definition clause is easiest to see.

``python_quality_analysis.statement_counting`` is the implementation
this rule governs, and where the two disagree this module is right.
``tests/python_quality_analysis/test_statement_count_differential.py``
holds that implementation to this rule, and the laws in
``tests/python_quality_analysis/test_statement_count_properties.py``
check the rule itself: reformatting is free, and extraction moves load
rather than removing it.

One addend is one **step**: one statement the reader walks. Two clauses
qualify that, and both follow from the definition rather than from what
``ast`` happens to make a node:

- **Prose costs nothing.** Prose is text placed in the source for the
  reader, so ``'a note'`` and ``# a note`` are the same prose in
  different punctuation. A comment is not a statement, so it costs
  nothing by construction; charging the quoted form would make the count
  depend on which punctuation the author chose. A docstring — the
  function's own contract — is the common case, and no positional test
  is needed: the clause holds wherever the literal sits. ``is_prose`` is
  that test, and it accepts a string literal only, because prose is a
  *constant*: an f-string computes its text when it runs, so ``f'a
  note'`` is a step as much as ``f'{name} was seen'`` is.
- **A nested definition costs one.** Its name discharges its body,
  exactly as a call to a function defined elsewhere does, so the reader
  holds the name and not the steps behind it. The body is measured on
  its own by its own ``count_of_function`` call. This matches the scope
  rule in ``spec/nesting_depth.py``, where a nested ``def`` resets the
  depth.

Everything a physical-line count charged for and this does not — a
closing delimiter, a decorator, a comment, a blank line, the wrapping a
formatter chose for one long call — is absent from the definition rather
than exempted by it. There is no rule to remember, because none of them
is a statement.

Where this diverges from SMELL-H2, and why
------------------------------------------

Both smells are counts over the same syntax, so a reader will expect
them to agree; they answer different questions, and two rows show it.

- **A test's conjuncts.** ``if first and second and third:`` charges its
  body 3 for SMELL-H2 and 1 here. Q-enter asks what is carried *into* a
  block, and all three propositions are available inside it; Q-read asks
  how many steps precede a line, and the conjunction is consumed by the
  statement it gates.
- **A ``match`` case.** Q-enter charges 1 per case, because entering one
  means the subject matched that pattern. Here a ``case`` header charges
  nothing: it opens a clause of the ``match`` rather than a step of its
  own, the same as ``else``, ``except``, and ``finally``. A twelve-case
  dispatch therefore costs its case bodies and one for the ``match``.

  >>> count_of_source(
  ...     "def route(command, payload):\\n"
  ...     "    match command:\\n"
  ...     "        case 'send':\\n"
  ...     "            return payload\\n"
  ...     "        case 'drop':\\n"
  ...     "            return None\\n"
  ...     "        case _:\\n"
  ...     "            raise ValueError(command)\\n"
  ... )
  4

An ``elif`` is where they agree, and for one reason on both sides:
Python gives it a nested ``ast.If`` node, so Q-enter charges the earlier
negations and Q-read charges the extra statement.

>>> count_of_source(
...     "def label(first, second):\\n"
...     "    if first:\\n"
...     "        return 'first'\\n"
...     "    elif second:\\n"
...     "        return 'second'\\n"
...     "    return 'neither'\\n"
... )
5
"""

import ast

NEW_SCOPE = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
CLAUSE_HOLDERS = (ast.ExceptHandler, ast.match_case)

type ClauseOwner = ast.stmt | ast.ExceptHandler | ast.match_case


def is_prose(statement: ast.stmt) -> bool:
    """Return whether a statement is a bare string literal and nothing
    else.

    >>> body = ast.parse("'Return the total.'\\nreturn 1\\n").body
    >>> [is_prose(statement) for statement in body]
    [True, False]

    A string that is *used* is not prose — it is an operand of a step:

    >>> is_prose(ast.parse('label = "total"').body[0])
    False
    """
    if not isinstance(statement, ast.Expr):
        return False
    return isinstance(statement.value, ast.Constant) and isinstance(
        statement.value.value, str
    )


def nested_statements(owner: ClauseOwner) -> list[ast.stmt]:
    """Return the statements the clauses of one statement enclose.

    A statement's clauses are the only place a statement can hold
    another statement, so this is a complete account of nesting without
    a per-construct table: whatever ``ast`` nests under ``if``,
    ``else``, ``try``, ``finally``, ``with``, or a loop is found the
    same way. ``except`` and ``case`` are not statements themselves, so
    their bodies are one step further down.

    >>> statement = ast.parse(
    ...     "try:\\n"
    ...     "    connect()\\n"
    ...     "except OSError:\\n"
    ...     "    retry()\\n"
    ...     "finally:\\n"
    ...     "    close()\\n"
    ... ).body[0]
    >>> len(nested_statements(statement))
    3

    An expression holds no statements, however much it computes, so a
    comprehension contributes nothing to find:

    >>> statement = ast.parse("total = [x for x in rows]").body[0]
    >>> len(nested_statements(statement))
    0
    """
    return [
        statement
        for child in ast.iter_child_nodes(owner)
        for statement in statements_of_child(child)
    ]


def statements_of_child(child: ast.AST) -> list[ast.stmt]:
    """Return what one child node contributes to its owner's clause
    bodies.

    A statement is itself one; a clause holder contributes the
    statements of its own body; anything else is an expression and
    contributes none.

    >>> handler = ast.parse(
    ...     "try:\\n"
    ...     "    connect()\\n"
    ...     "except OSError:\\n"
    ...     "    retry()\\n"
    ...     "    reset()\\n"
    ... ).body[0].handlers[0]
    >>> len(statements_of_child(handler))
    2
    """
    if isinstance(child, ast.stmt):
        return [child]
    if isinstance(child, CLAUSE_HOLDERS):
        return nested_statements(child)
    return []


def count_of_statement(statement: ast.stmt) -> int:
    """Return the steps one statement contributes, its own clauses
    included.

    A compound statement is a step of its own — the reader holds that
    control splits here — plus everything its clauses hold:

    >>> count_of_statement(
    ...     ast.parse(
    ...         "if ready:\\n    send()\\nelse:\\n    wait()\\n"
    ...     ).body[0]
    ... )
    3

    A nested definition stops the recursion at 1, whatever its body
    does:

    >>> count_of_statement(
    ...     ast.parse(
    ...         "def inner(value):\\n    return value + 1\\n"
    ...     ).body[0]
    ... )
    1
    """
    if isinstance(statement, NEW_SCOPE):
        return 1
    if is_prose(statement):
        return 0
    return 1 + count_of_body(nested_statements(statement))


def count_of_body(body: list[ast.stmt]) -> int:
    """Return the steps a body holds: the sum, not the maximum.

    The sum is what makes this a different question from nesting depth.
    Two sibling statements are two things to read even though neither
    encloses the other, so nothing about them cancels.

    >>> count_of_body(ast.parse("send(first)\\nsend(second)\\n").body)
    2
    """
    return sum(count_of_statement(statement) for statement in body)


def count_of_function(node: ast.stmt) -> int:
    """Return the count for one function; every other node reports 0.

    A class reports 0 as well. Q-read is not asked about a class body:
    each method in it is a function body, measured on its own, and the
    class costs one step for its name where it is defined. Use
    ``count_of_module`` for a whole file, which is the same rule applied
    to the top-level body.

    >>> count_of_function(ast.parse("total = 1\\n").body[0])
    0
    >>> count_of_function(
    ...     ast.parse("class Holder:\\n    limit = 3\\n").body[0]
    ... )
    0
    """
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return 0
    return count_of_body(node.body)


def count_of_module(tree: ast.Module) -> int:
    """Return what a file asks a reader to hold: its top-level steps.

    The same rule at the outermost scope, and the nested-definition
    clause is what makes the number meaningful there. A module's count
    is its imports, its constants, and **one per definition it exports**
    — the names a reader must hold to use the file — not the sum of
    every statement inside them. Each of those bodies is separately
    bounded by its own count.

    >>> tree = ast.parse(
    ...     "'Rounding helpers.'\\n"
    ...     "\\n"
    ...     "import math\\n"
    ...     "\\n"
    ...     "PRECISION = 2\\n"
    ...     "\\n"
    ...     "\\n"
    ...     "def round_half_up(value):\\n"
    ...     "    shifted = value * 10**PRECISION\\n"
    ...     "    return math.floor(shifted + 0.5) / 10**PRECISION\\n"
    ... )
    >>> count_of_module(tree)
    3
    """
    return count_of_body(tree.body)


def count_of_source(source: str) -> int:
    """Return the count of the single function defined in source.

    A convenience for stating anchors; the rule itself is
    ``count_of_function``.

    >>> count_of_source(
    ...     "def add(left, right):\\n    return left + right\\n"
    ... )
    1

    A docstring is prose, and the wrapping a formatter chose for one
    call is not a step, so this function holds three things and not
    seven lines:

    >>> count_of_source(
    ...     "def report(name, total, limit):\\n"
    ...     "    'Raise when the total is over the limit.'\\n"
    ...     "    if total <= limit:\\n"
    ...     "        return\\n"
    ...     "    raise ValueError(\\n"
    ...     "        f'{name} reported {total}, '\\n"
    ...     "        f'which is over the limit of {limit}'\\n"
    ...     "    )\\n"
    ... )
    3

    Flattened dispatch is where this rule bites and nesting depth does
    not. Nine sibling guards enclose nothing, so the depth stays 1,
    while the reader still walks nineteen steps:

    >>> branches = "".join(
    ...     f"    if code == {code}:\\n        return '{code}'\\n"
    ...     for code in range(200, 209)
    ... )
    >>> count_of_source(
    ...     f"def describe(code):\\n{branches}    return '?'\\n"
    ... )
    19
    """
    return count_of_function(ast.parse(source).body[0])
