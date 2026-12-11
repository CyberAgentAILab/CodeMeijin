"""Parse Python files to extract function metadata (calls, delegation,
nesting)."""

from __future__ import annotations

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from python_quality_analysis.conditional_guard_analysis import (
    GuardExpressionOccurrence,
    find_guard_expression_occurrences,
)
from python_quality_analysis.docstring_nodes import is_docstring_node
from python_quality_analysis.name_bindings import function_bound_names
from python_quality_analysis.nesting_analysis import compute_nesting_depth

# Bound implicitly by Python at call time, so not part of the argument
# list a caller must supply — excluded from the SMELL-H1 parameter
# count.
_RECEIVER_PARAMETER_NAMES = ("self", "cls")


@dataclass(frozen=True)
class FunctionInfo:
    name: str
    qualified_name: str
    file_path: str
    lineno: int
    nesting_depth: int
    is_pure_delegator: bool
    calls: tuple[str, ...] = ()
    parameter_count: int = 0
    guard_expression_occurrences: tuple[GuardExpressionOccurrence, ...] = ()
    # Names the function and the functions enclosing it bind. A call
    # whose first segment is one of them reads that binding, not a
    # module-level name, so it resolves to no project function.
    bound_names: frozenset[str] = frozenset()


def parse_file_functions(file_path: str) -> dict[str, FunctionInfo]:
    """Parse a Python file and return info for each top-level and nested
    function."""
    source = Path(file_path).read_text(encoding="utf-8")
    return functions_from_source(source, file_path)


def functions_from_source(
    source: str, file_path: str = "<source>"
) -> dict[str, FunctionInfo]:
    """Parse source text and return info for each top-level and nested
    function.

    Example:
        >>> sorted(functions_from_source("def a(): pass"))
        ['a']
    """
    tree = ast.parse(source, filename=file_path)
    return dict(
        _functions_in(tree, file_path, prefix="", enclosing_names=frozenset())
    )


def _prefix_for_children(statement: ast.stmt, prefix: str) -> str:
    """The qualified-name prefix the children of statement are reached
    under.

    A class or function contributes its own name; a compound statement
    such as if/for/try is transparent to naming, so a def guarded by one
    is still collected under the prefix the guard was reached under.

    Example:
        >>> _prefix_for_children(ast.parse("class A: pass").body[0], "")
        'A.'
        >>> _prefix_for_children(ast.parse("if x: pass").body[0], "A.")
        'A.'
    """
    if isinstance(
        statement, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        return f"{prefix}{statement.name}."
    return prefix


def _names_for_children(
    statement: ast.stmt, enclosing_names: frozenset[str]
) -> frozenset[str]:
    """The names bound for the code nested in statement.

    A function adds the names it binds, because its nested functions
    read them. A class adds none, because its methods do not see the
    names of the class body.

    Example:
        >>> tree = ast.parse("def f(a): pass\\nclass K:\\n    b = 1")
        >>> function, class_statement = tree.body
        >>> sorted(_names_for_children(function, frozenset({"x"})))
        ['a', 'x']
        >>> sorted(_names_for_children(class_statement, frozenset()))
        []
    """
    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return enclosing_names | function_bound_names(statement)
    return enclosing_names


def _functions_in(
    node: ast.AST,
    file_path: str,
    prefix: str,
    enclosing_names: frozenset[str],
) -> Iterator[tuple[str, FunctionInfo]]:
    """Yield (qualified name, info) for every function defined under
    node.

    Yielded in walk order, so building a mapping from the pairs lets a
    later definition win a name clash.

    Example:
        >>> tree = ast.parse("class A:\\n def go(self): pass")
        >>> found = _functions_in(
        ...     tree, "<source>", prefix="",
        ...     enclosing_names=frozenset())
        >>> [name for name, _ in found]
        ['A.go']
    """
    for child in ast.iter_child_nodes(node):
        # A def can only nest inside another statement's body
        # (if/for/while/with/try/match), so expressions never carry
        # one — skip them up front.
        if not isinstance(child, ast.stmt):
            continue
        child_names = _names_for_children(child, enclosing_names)
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualified = f"{prefix}{child.name}"
            yield (
                qualified,
                _build_function_info(child, qualified, file_path, child_names),
            )
        yield from _functions_in(
            child,
            file_path,
            _prefix_for_children(child, prefix),
            child_names,
        )


def _build_function_info(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    qualified_name: str,
    file_path: str,
    bound_names: frozenset[str],
) -> FunctionInfo:
    """Create a FunctionInfo from an AST function node."""
    return FunctionInfo(
        name=node.name,
        qualified_name=qualified_name,
        file_path=file_path,
        lineno=node.lineno,
        nesting_depth=compute_nesting_depth(node),
        is_pure_delegator=detect_pure_delegator(node),
        calls=tuple(extract_calls(node)),
        parameter_count=count_parameters(node),
        guard_expression_occurrences=tuple(
            find_guard_expression_occurrences(node)
        ),
        bound_names=bound_names,
    )


def count_parameters(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count the parameters a caller must supply to a function.

    Counting policy for SMELL-H1 (function has more than 5 parameters):
      - positional-only, regular, and keyword-only parameters count 1
        each
      - ``*args`` and ``**kwargs`` count 1 each — callers still have to
        understand what goes into them
      - a leading ``self`` or ``cls`` is excluded regardless of context;
        detection is by name, so a module-level function whose first
        parameter happens to be named ``self`` is deliberately
        undercounted

    Examples:
        >>> import ast
        >>> source = "def f(a, b, /, c, *args, d, **kw): pass"
        >>> count_parameters(ast.parse(source).body[0])
        6
        >>> count_parameters(
        ...     ast.parse("def m(self, a, b): pass").body[0]
        ... )
        2
        >>> count_parameters(ast.parse("def f(): pass").body[0])
        0
    """
    arguments = node.args
    positional = arguments.posonlyargs + arguments.args
    count = len(positional) + len(arguments.kwonlyargs)
    if arguments.vararg is not None:
        count += 1
    if arguments.kwarg is not None:
        count += 1
    if positional and positional[0].arg in _RECEIVER_PARAMETER_NAMES:
        count -= 1
    return count


def detect_pure_delegator(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> bool:
    """Check if a function body is just `return other_func(...)` or
    `other_func()`.

    Rejects cases with nested calls in arguments (e.g. `return f(g())`),
    which are non-trivial wrappers rather than pure delegators.

    Examples:
        >>> import ast
        >>> detect_pure_delegator(
        ...     ast.parse("def a(): return f()").body[0]
        ... )
        True
        >>> detect_pure_delegator(
        ...     ast.parse("def a(): return f(g())").body[0]
        ... )
        False
    """
    body = _body_without_docstring(node)
    if len(body) != 1:
        return False
    delegated = _delegated_expression(body[0])
    if delegated is None:
        return False
    return _is_simple_call(delegated)


def _body_without_docstring(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[ast.stmt]:
    """The statements of a function body, less a leading docstring.

    A docstring is not work the function does, so a documented one-line
    forwarder is still a forwarder.

    Example:
        >>> body = _body_without_docstring(
        ...     ast.parse('def a():\\n "d"\\n f()').body[0]
        ... )
        >>> len(body)
        1
    """
    body = node.body
    if body and is_docstring_node(body[0]):
        return body[1:]
    return body


def _delegated_expression(statement: ast.stmt) -> ast.expr | None:
    """The expression a single-statement body forwards to, if it
    forwards.

    A bare ``return`` forwards nothing, so it yields None rather than an
    expression to inspect.

    Example:
        >>> node = _delegated_expression(ast.parse("f()").body[0])
        >>> type(node).__name__
        'Call'
        >>> _delegated_expression(ast.parse("return").body[0]) is None
        True
    """
    if isinstance(statement, ast.Return):
        return statement.value
    if isinstance(statement, ast.Expr):
        return statement.value
    return None


def _is_simple_call(node: ast.expr) -> bool:
    """Check if node is a Call with no nested Call nodes in its
    arguments.

    Example:
        >>> import ast
        >>> _is_simple_call(ast.parse("f()", mode="eval").body)
        True
    """
    if not isinstance(node, ast.Call):
        return False
    for arg in node.args:
        if _contains_call(arg):
            return False
    for keyword in node.keywords:
        if _contains_call(keyword.value):
            return False
    return True


def _contains_call(node: ast.expr) -> bool:
    """Check if an AST expression contains any Call node.

    Example:
        >>> import ast
        >>> _contains_call(ast.parse("f(g())", mode="eval").body)
        True
    """
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            return True
    return False


def extract_calls(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    """Extract names of all functions called within a function body.

    Example:
        >>> import ast
        >>> extract_calls(
        ...     ast.parse("def a(): f(); obj.method()").body[0]
        ... )
        ['f', 'obj.method']
    """
    calls: list[str] = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        name = _resolve_call_name(child.func)
        if name is not None:
            calls.append(name)
    return calls


def _resolve_call_name(node: ast.expr) -> str | None:
    """Resolve a call target expression to a dotted name, or None if
    unresolvable.

    A method called on a computed receiver, such as ``f().g()``, is
    unresolvable. Its bare attribute name would match an unrelated
    module function of the same name and invent a call-graph edge, and a
    missed edge costs less than a false SMELL-C4 report.

    Examples:
        >>> import ast
        >>> _resolve_call_name(
        ...     ast.parse("a.b.c()", mode="eval").body.func
        ... )
        'a.b.c'
        >>> _resolve_call_name(ast.parse("f()", mode="eval").body.func)
        'f'
        >>> print(
        ...     _resolve_call_name(
        ...         ast.parse("f().g()", mode="eval").body.func
        ...     )
        ... )
        None
    """
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _resolve_call_name(node.value)
        if prefix is None:
            return None
        return f"{prefix}.{node.attr}"
    return None
