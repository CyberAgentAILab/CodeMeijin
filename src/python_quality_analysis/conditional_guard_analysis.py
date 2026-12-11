"""Detect guard/validation logic written as expressions instead of early
returns.

Locates the flat forms of the early-return anti-pattern (SMELL-H10) that
stay at nesting depth 1-2 and therefore evade the deep-nesting detector
(SMELL-H2):

- Validation fallback ternary: a conditional expression whose test is a
  guard predicate (``isinstance``, ``is None``/``is not None``, or
  truthiness of the value expression itself) and where exactly one
  branch is a constant/default.
- Single-variable assignment chain: an ``if/elif/else`` chain whose
  branches only assign the same variable, which is returned immediately
  afterwards.
- Stacked ternary: a conditional expression nested inside another one.

A single value-mapping ternary such as ``'A' if score > 80 else 'B'`` is
endorsed by the guidelines and is deliberately not reported: its test is
not a guard predicate, and mapping both outcomes to constants is
selection, not validation.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from typing import NamedTuple, TypeGuard

VALIDATION_FALLBACK_DETAIL = (
    "validation fallback written as a conditional expression"
    " (use a guard clause with an early return)"
)
ASSIGNMENT_CHAIN_DETAIL = (
    "if/elif/else only assigns one variable that is returned right after"
    " (return directly from each branch)"
)
STACKED_TERNARY_DETAIL = (
    "conditional expression nested inside another conditional expression"
    " (use early returns)"
)

# Nested defs get their own FunctionInfo, so their occurrences must not
# also be attributed to the enclosing function.
_NEW_SCOPE_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_STATEMENT_BODY_ATTRS = ("body", "orelse", "finalbody")


class GuardExpressionOccurrence(NamedTuple):
    line: int
    details: str


def find_guard_expression_occurrences(
    node: ast.AST,
) -> list[GuardExpressionOccurrence]:
    """Return SMELL-H10 occurrences (line + diagnosis) inside one
    function.

    Answers: "where does this function hide validation or branching
    inside an expression instead of using early returns?" Returns [] for
    non-function nodes (FunctionDef or AsyncFunctionDef required).
    Results are sorted by line number.

    Examples:

    A validation fallback ternary is reported:

    >>> import ast
    >>> source = (
    ...     "def edited_path(tool_input):\\n"
    ...     "    return tool_input.get('p')"
    ...     " if isinstance(tool_input, dict) else ''\\n"
    ... )
    >>> function = ast.parse(source).body[0]
    >>> find_guard_expression_occurrences(function)[0].line
    2

    An if/elif/else chain assigning one variable and returning it is
    reported:

    >>> source = (
    ...     "def label(x):\\n"
    ...     "    if x < 0:\\n"
    ...     "        value = 'negative'\\n"
    ...     "    else:\\n"
    ...     "        value = 'positive'\\n"
    ...     "    return value\\n"
    ... )
    >>> function = ast.parse(source).body[0]
    >>> find_guard_expression_occurrences(function)[0].line
    2

    A single value-mapping ternary is endorsed and never reported:

    >>> source = (
    ...     "def grade(score):\\n"
    ...     "    return 'A' if score > 80 else 'B'\\n"
    ... )
    >>> function = ast.parse(source).body[0]
    >>> find_guard_expression_occurrences(function)
    []
    """
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return []
    occurrences = _ternary_occurrences(node) + _assignment_chain_occurrences(
        node
    )
    return sorted(occurrences)


def _walk_own_scope(node: ast.AST) -> Iterator[ast.AST]:
    """Yield all descendant nodes, excluding nested function/class
    scopes."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, _NEW_SCOPE_TYPES):
            continue
        yield child
        yield from _walk_own_scope(child)


def _ternary_occurrences(
    function_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[GuardExpressionOccurrence]:
    """Collect the stacked-ternary and validation-fallback
    occurrences."""
    occurrences: list[GuardExpressionOccurrence] = []
    for child in _walk_own_scope(function_node):
        if not isinstance(child, ast.IfExp):
            continue
        details = _classify_ternary(child)
        if details is None:
            continue
        occurrences.append(GuardExpressionOccurrence(child.lineno, details))
    return occurrences


def _classify_ternary(expression: ast.IfExp) -> str | None:
    """Return the diagnosis for a conditional expression, or None if
    endorsed.

    Example:
        >>> import ast
        >>> ternary = ast.parse("a if p else b", mode="eval").body
        >>> _classify_ternary(ternary) is None
        True
    """
    contains_nested = _contains_conditional_expression(
        expression.body
    ) or _contains_conditional_expression(expression.orelse)
    if contains_nested:
        return STACKED_TERNARY_DETAIL
    if _is_validation_fallback(expression):
        return VALIDATION_FALLBACK_DETAIL
    return None


def _contains_conditional_expression(expression: ast.expr) -> bool:
    """Check whether an expression contains a conditional expression
    anywhere.

    Example:
        >>> import ast
        >>> call = ast.parse("f(a if p else b)", mode="eval").body
        >>> _contains_conditional_expression(call)
        True
    """
    return any(isinstance(child, ast.IfExp) for child in ast.walk(expression))


def _is_validation_fallback(expression: ast.IfExp) -> bool:
    """Check for a guard-predicate test with exactly one
    constant/default branch.

    Requiring exactly one default branch keeps value-mapping ternaries
    like ``'missing' if x is None else 'present'`` (both branches
    constant) out of the report — mapping both outcomes to values is
    selection, not validation.
    """
    body_is_default = _is_default_value(expression.body)
    orelse_is_default = _is_default_value(expression.orelse)
    if body_is_default == orelse_is_default:
        return False
    value_branch = expression.orelse if body_is_default else expression.body
    return _is_guard_predicate(expression.test, value_branch)


def _is_guard_predicate(test: ast.expr, value_branch: ast.expr) -> bool:
    """Check if a ternary test validates rather than selects.

    Guard predicates: ``isinstance(...)``, ``... is None`` / ``is not
    None``, and truthiness of the value expression itself (``x if x else
    default``). A leading ``not`` is transparent.
    """
    predicate = _unwrap_negation(test)
    if _is_isinstance_call(predicate):
        return True
    if _is_none_comparison(predicate):
        return True
    return ast.dump(predicate) == ast.dump(value_branch)


def _unwrap_negation(test: ast.expr) -> ast.expr:
    """Return the operand of a ``not`` expression, or the expression
    itself."""
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return test.operand
    return test


def _is_isinstance_call(expression: ast.expr) -> bool:
    """Check if an expression is an ``isinstance(...)`` call.

    Example:
        >>> import ast
        >>> call = ast.parse("isinstance(x, str)", mode="eval").body
        >>> _is_isinstance_call(call)
        True
    """
    if not isinstance(expression, ast.Call):
        return False
    return (
        isinstance(expression.func, ast.Name)
        and expression.func.id == "isinstance"
    )


def _is_none_comparison(expression: ast.expr) -> bool:
    """Check if an expression is ``... is None`` or ``... is not None``.

    Example:
        >>> import ast
        >>> comparison = ast.parse("x is not None", mode="eval").body
        >>> _is_none_comparison(comparison)
        True
    """
    if not isinstance(expression, ast.Compare) or len(expression.ops) != 1:
        return False
    if not isinstance(expression.ops[0], (ast.Is, ast.IsNot)):
        return False
    comparator = expression.comparators[0]
    return isinstance(comparator, ast.Constant) and comparator.value is None


def _is_default_value(expression: ast.expr) -> bool:
    """Check if an expression is a constant/default fallback value.

    ALL_CAPS names count: the guidelines (SMELL-M4) prescribe extracting
    magic values into named constants, and following that advice must
    not let a validation fallback escape detection.

    Examples:
        >>> import ast
        >>> _is_default_value(ast.parse("''", mode="eval").body)
        True
        >>> name = ast.parse("DEFAULT_TIMEOUT", mode="eval").body
        >>> _is_default_value(name)
        True
        >>> _is_default_value(ast.parse("computed()", mode="eval").body)
        False
    """
    if isinstance(expression, ast.Constant):
        return True
    if isinstance(expression, ast.Name):
        return expression.id.isupper()
    if isinstance(expression, (ast.List, ast.Tuple, ast.Set)):
        return not expression.elts
    if isinstance(expression, ast.Dict):
        return not expression.keys
    return False


def _assignment_chain_occurrences(
    function_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[GuardExpressionOccurrence]:
    """Collect the single-variable if/elif/else assignment chain
    occurrences."""
    occurrences: list[GuardExpressionOccurrence] = []
    for body in _own_scope_statement_bodies(function_node):
        occurrences.extend(_chains_in_body(body))
    return occurrences


def _own_scope_statement_bodies(
    function_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[list[ast.stmt]]:
    """Collect every statement list in the function, excluding nested
    scopes."""
    bodies = [function_node.body]
    for child in _walk_own_scope(function_node):
        bodies.extend(_statement_bodies_of(child))
    return bodies


def _is_statement_body(child: object) -> TypeGuard[list[ast.stmt]]:
    """Whether an AST attribute holds a non-empty list of statements.

    Example:
        >>> _is_statement_body(ast.parse("flag = 1").body)
        True
        >>> _is_statement_body([])
        False
        >>> _is_statement_body("body")
        False
    """
    return (
        isinstance(child, list)
        and bool(child)
        and isinstance(child[0], ast.stmt)
    )


def _statement_bodies_of(node: ast.AST) -> list[list[ast.stmt]]:
    """Extract the statement lists directly attached to one AST node."""
    bodies: list[list[ast.stmt]] = []
    for attribute_name in _STATEMENT_BODY_ATTRS:
        child = getattr(node, attribute_name, None)
        if _is_statement_body(child):
            bodies.append(child)
    return bodies


def _chains_in_body(body: list[ast.stmt]) -> list[GuardExpressionOccurrence]:
    """Find assignment chains immediately followed by a return of the
    variable."""
    occurrences: list[GuardExpressionOccurrence] = []
    for index, statement in enumerate(body[:-1]):
        variable = _chain_assignment_target(statement)
        if variable is None:
            continue
        if not _is_return_of_name(body[index + 1], variable):
            continue
        occurrences.append(
            GuardExpressionOccurrence(
                statement.lineno, ASSIGNMENT_CHAIN_DETAIL
            )
        )
    return occurrences


def _chain_assignment_target(statement: ast.stmt) -> str | None:
    """Return the variable name when an if/elif/else chain only assigns
    it.

    Requires a terminal ``else``: a chain without one may legitimately
    rely on an earlier value (the endorsed transformation-pipeline
    pattern), so only exhaustive chains are reported.

    Example:
        >>> import ast
        >>> source = (
        ...     "if a:\\n    value = 1\\n"
        ...     "elif b:\\n    value = 2\\n"
        ...     "else:\\n    value = 3\\n"
        ... )
        >>> _chain_assignment_target(ast.parse(source).body[0])
        'value'
    """
    if not isinstance(statement, ast.If) or not statement.orelse:
        return None
    variable = _single_assignment_target(statement.body)
    if variable is None:
        return None
    if _else_branches_assign(statement.orelse, variable):
        return variable
    return None


def _else_branches_assign(orelse: list[ast.stmt], variable: str) -> bool:
    """Check that every elif/else branch is a single assignment to the
    variable."""
    continuation = _elif_continuation(orelse)
    if continuation is None:
        return _single_assignment_target(orelse) == variable
    if not continuation.orelse:
        return False
    if _single_assignment_target(continuation.body) != variable:
        return False
    return _else_branches_assign(continuation.orelse, variable)


def _elif_continuation(orelse: list[ast.stmt]) -> ast.If | None:
    """Return the elif statement when the orelse continues the chain,
    else None.

    ``else: if ...:`` is AST-identical to ``elif ...:`` and is treated
    the same way, matching the nesting analysis.
    """
    if len(orelse) != 1:
        return None
    statement = orelse[0]
    if isinstance(statement, ast.If):
        return statement
    return None


def _single_assignment_target(body: list[ast.stmt]) -> str | None:
    """Return the assigned name when a body is exactly one single-name
    assignment.

    Example:
        >>> import ast
        >>> _single_assignment_target(ast.parse("value = 1").body)
        'value'
        >>> body = ast.parse("value = 1\\nlog()").body
        >>> _single_assignment_target(body) is None
        True
    """
    if len(body) != 1 or not isinstance(body[0], ast.Assign):
        return None
    targets = body[0].targets
    if len(targets) != 1 or not isinstance(targets[0], ast.Name):
        return None
    return targets[0].id


def _is_return_of_name(statement: ast.stmt, variable: str) -> bool:
    """Check if a statement is ``return <variable>``.

    Example:
        >>> import ast
        >>> statement = ast.parse("return value").body[0]
        >>> _is_return_of_name(statement, "value")
        True
    """
    if not isinstance(statement, ast.Return):
        return False
    return (
        isinstance(statement.value, ast.Name)
        and statement.value.id == variable
    )
