"""Find every function of a module with its class-qualified name.

A single-file detector reports a finding against a function's name as
the reader sees it: ``ApiClient.snapshot`` for a method, ``outer.inner``
for a nested function.
"""

from __future__ import annotations

import ast

type FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


def prefix_for_children(node: ast.AST, prefix: str) -> str:
    """The qualified-name prefix the children of node are reached under.

    A class or function contributes its own name; every other node is
    transparent to naming, so its children keep the prefix it was
    reached under.

    Example:
        >>> prefix_for_children(ast.parse("class A: pass").body[0], "")
        'A.'
        >>> prefix_for_children(ast.parse("x = 1").body[0], "A.")
        'A.'
    """
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return f"{prefix}{node.name}."
    return prefix


def collect_named_functions(
    tree: ast.AST,
) -> list[tuple[str, FunctionNode]]:
    """Collect every function with its class-qualified name.

    Example:
        >>> tree = ast.parse("class A:\\n def go(self): pass")
        >>> [name for name, _ in collect_named_functions(tree)]
        ['A.go']
    """
    collected: list[tuple[str, FunctionNode]] = []
    pending: list[tuple[ast.AST, str]] = [
        (child, "") for child in ast.iter_child_nodes(tree)
    ]
    while pending:
        node, prefix = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            collected.append((f"{prefix}{node.name}", node))
        pending.extend(
            (child, prefix_for_children(node, prefix))
            for child in ast.iter_child_nodes(node)
        )
    return collected
