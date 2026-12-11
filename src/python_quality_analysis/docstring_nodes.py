"""Recognize the AST node a docstring is: a bare string literal
statement."""

import ast


def is_docstring_node(node: ast.stmt) -> bool:
    """Return True if node is an AST expression containing a string
    constant.

    This identifies docstring statements: bare string literals that
    appear as statements (ast.Expr wrapping ast.Constant with a str
    value). Callers are responsible for verifying the node is the first
    statement in a docstring-eligible container.

    Examples:
        >>> import ast
        >>> is_docstring_node(ast.parse("'a docstring'").body[0])
        True
        >>> is_docstring_node(ast.parse("x = 1").body[0])
        False
    """
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )
