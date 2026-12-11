"""Names a scope binds, read from the syntax tree.

A call whose first segment is one of these names reads that binding at
runtime, not the module-level function, class or import of the same
name. ``resolve_callee`` uses them to resolve such a call to nothing.
"""

from __future__ import annotations

import ast
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping
from enum import Enum
from operator import attrgetter
from typing import Any

from python_quality_analysis.named_functions import FunctionNode


def _assigned_name(node: ast.Name) -> str | None:
    """The name a Name node binds, or None when it only reads one.

    A ``del`` target binds too: ``del x`` makes ``x`` local to its
    scope, so the module-level name stays hidden.

    Example:
        >>> _assigned_name(ast.parse("x = 1").body[0].targets[0])
        'x'
        >>> print(_assigned_name(ast.parse("x", mode="eval").body))
        None
    """
    if isinstance(node.ctx, ast.Load):
        return None
    return node.id


def _imported_name(alias: ast.alias) -> str:
    """The name an import alias binds in the importing scope.

    ``import a.b`` binds ``a``, the first segment of the module path.

    Example:
        >>> _imported_name(ast.parse("import a.b").body[0].names[0])
        'a'
        >>> _imported_name(
        ...     ast.parse("from m import f as g").body[0].names[0])
        'g'
    """
    return (alias.asname or alias.name).partition(".")[0]


# The node types that bind a name, each with a reader that returns the
# name, or None when that node binds nothing (``except E:`` without
# ``as``, or a match pattern that captures nothing).
_BOUND_NAME_READERS: Mapping[type[ast.AST], Callable[[Any], str | None]] = {
    ast.Name: _assigned_name,
    ast.alias: _imported_name,
    ast.arg: attrgetter("arg"),
    ast.FunctionDef: attrgetter("name"),
    ast.AsyncFunctionDef: attrgetter("name"),
    ast.ClassDef: attrgetter("name"),
    ast.ExceptHandler: attrgetter("name"),
    ast.MatchAs: attrgetter("name"),
    ast.MatchStar: attrgetter("name"),
    ast.MatchMapping: attrgetter("rest"),
}

# At module level a ``def`` is left out because the functions of a file
# already resolve before its imports, and an import because it binds
# the name the call resolves through rather than hiding it.
_MODULE_HIDING_READERS = {
    node_type: reader
    for node_type, reader in _BOUND_NAME_READERS.items()
    if node_type not in (ast.FunctionDef, ast.AsyncFunctionDef, ast.alias)
}

_NON_IMPORT_READERS = {
    node_type: reader
    for node_type, reader in _BOUND_NAME_READERS.items()
    if node_type is not ast.alias
}

Comprehension = ast.ListComp | ast.SetComp | ast.DictComp | ast.GeneratorExp
type FunctionSyntax = FunctionNode | ast.Lambda

BUILTINS_MODULE = "builtins"
ISINSTANCE = "isinstance"


class BuiltinBinding(Enum):
    """An import whose source identifies the built-in being called.

    Example:
        >>> BuiltinBinding.ISINSTANCE is BuiltinBinding.MODULE
        False
    """

    ISINSTANCE = "isinstance"
    MODULE = "module"


_BUILTIN_IMPORTS = {
    BUILTINS_MODULE: BuiltinBinding.MODULE,
    f"{BUILTINS_MODULE}.{ISINSTANCE}": BuiltinBinding.ISINSTANCE,
}


def _bound_names(
    nodes: Iterable[ast.AST],
    readers: Mapping[type[ast.AST], Callable[[Any], str | None]],
) -> frozenset[str]:
    """The names that nodes bind, read with the reader of each type.

    Example:
        >>> nodes = ast.walk(ast.parse("a = b"))
        >>> sorted(_bound_names(nodes, _BOUND_NAME_READERS))
        ['a']
    """
    candidates = (
        readers[type(node)](node) for node in nodes if type(node) in readers
    )
    return frozenset(name for name in candidates if name is not None)


def _same_scope_nodes(roots: Iterable[ast.AST]) -> Iterator[ast.AST]:
    """Yield roots and descendants in the same scope.

    Definition-time expressions share the enclosing scope. Inside a
    comprehension, only assignment expressions bind in that scope.

    Example:
        >>> tree = ast.parse("if x:\\n    a = 1\\ndef f():\\n    b = 2")
        >>> nodes = _same_scope_nodes(tree.body)
        >>> [type(found).__name__ for found in nodes
        ...  if isinstance(found, ast.stmt)]
        ['If', 'Assign', 'FunctionDef']
    """
    pending = [(root, False) for root in reversed(tuple(roots))]
    while pending:
        node, inside_comprehension = pending.pop()
        yield from _binding_nodes(node, inside_comprehension)
        children_in_comprehension = inside_comprehension or isinstance(
            node, Comprehension
        )
        pending.extend(
            (child, children_in_comprehension)
            for child in reversed(tuple(_same_scope_children(node)))
        )


def _binding_nodes(
    node: ast.AST, inside_comprehension: bool
) -> tuple[ast.AST, ...]:
    """Return the nodes that can bind in the enclosing scope."""
    if not inside_comprehension:
        return (node,)
    if isinstance(node, ast.NamedExpr):
        return (node.target,)
    return ()


def _same_scope_children(node: ast.AST) -> Iterable[ast.AST]:
    """Children that can bind names in the node's enclosing scope."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        return _definition_binding_expressions(node)
    if isinstance(node, ast.ClassDef):
        return (*node.decorator_list, *node.bases, *node.keywords)
    if isinstance(node, ast.TypeAlias):
        return (node.name,)
    return ast.iter_child_nodes(node)


def _definition_binding_expressions(
    node: FunctionSyntax,
) -> tuple[ast.expr, ...]:
    """Include annotations evaluated in the enclosing scope."""
    expressions = function_definition_expressions(node)
    if isinstance(node, ast.Lambda) or node.type_params:
        return expressions
    return (*expressions, *function_annotations(node))


def function_definition_expressions(
    node: FunctionSyntax,
) -> tuple[ast.expr, ...]:
    """Expressions evaluated in the enclosing scope at definition time.

    Example:
        >>> node = ast.parse("@wrap\\ndef f(arg=0): pass").body[0]
        >>> expressions = function_definition_expressions(node)
        >>> [ast.unparse(expr) for expr in expressions]
        ['wrap', '0']
    """
    keyword_defaults = (
        default for default in node.args.kw_defaults if default is not None
    )
    defaults = (*node.args.defaults, *keyword_defaults)
    if isinstance(node, ast.Lambda):
        return defaults
    return (*node.decorator_list, *defaults)


def function_annotations(node: FunctionNode) -> tuple[ast.expr, ...]:
    """Return the annotations on a function's signature.

    Example:
        >>> node = ast.parse("def f(arg: int) -> str: pass").body[0]
        >>> [ast.unparse(expr) for expr in function_annotations(node)]
        ['int', 'str']
    """
    parameters = tuple(
        argument.annotation
        for argument in ast.iter_child_nodes(node.args)
        if isinstance(argument, ast.arg) and argument.annotation is not None
    )
    if node.returns is None:
        return parameters
    return (*parameters, node.returns)


def _global_names(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> frozenset[str]:
    """Names declared ``global`` in the function's scope.

    A ``global`` in a nested function declares the name for that nested
    function only, so it is not read.

    Example:
        >>> source = (
        ...     "def f():\\n    global a\\n"
        ...     "    def g():\\n        global b")
        >>> sorted(_global_names(ast.parse(source).body[0]))
        ['a']
    """
    return frozenset(
        name
        for found in _same_scope_nodes(node.body)
        if isinstance(found, ast.Global)
        for name in found.names
    )


def function_parameter_names(arguments: ast.arguments) -> frozenset[str]:
    """The names the parameters of a signature bind.

    A default is not read: it runs in the enclosing scope.

    Example:
        >>> source = "def f(a, /, b=lambda c: c, *d, e, **g): pass"
        >>> arguments = ast.parse(source).body[0].args
        >>> sorted(function_parameter_names(arguments))
        ['a', 'b', 'd', 'e', 'g']
    """
    parameters = [
        *arguments.posonlyargs,
        *arguments.args,
        arguments.vararg,
        *arguments.kwonlyargs,
        arguments.kwarg,
    ]
    return frozenset(
        parameter.arg for parameter in parameters if parameter is not None
    )


def function_bound_names(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> frozenset[str]:
    """The names a function binds in its own scope and nested scopes.

    Only the parameters and the body are read. The function's own name,
    its decorators, defaults and annotations belong to the enclosing
    scope. A name declared ``global`` refers to the module-level name,
    so it hides nothing.

    Nested scopes are not told apart: a name bound in a nested function,
    a lambda or a comprehension counts as bound by the function. A
    hidden name only costs a call-graph edge, and a missed edge costs
    less than a false SMELL-C4 report.

    Example:
        >>> source = (
        ...     "def f(a):\\n    global g\\n    g = 1\\n"
        ...     "    h = [c for c in a]")
        >>> sorted(function_bound_names(ast.parse(source).body[0]))
        ['a', 'c', 'h']
    """
    walked = (found for root in node.body for found in ast.walk(root))
    bound = function_parameter_names(node.args) | _bound_names(
        walked, _BOUND_NAME_READERS
    )
    return bound - _global_names(node)


def function_shadowing_names(
    node: FunctionSyntax,
) -> frozenset[str]:
    """Names in a function body that cannot refer to an outer local.

    Parameters, local bindings and explicit globals hide outer locals.
    A nonlocal declaration keeps referring to the enclosing binding.

    Example:
        >>> source = ("def f(arg):\\n    global shared\\n"
        ...           "    nonlocal captured\\n"
        ...           "    local = captured = 0")
        >>> sorted(function_shadowing_names(ast.parse(source).body[0]))
        ['arg', 'local', 'shared']
    """
    body = (node.body,) if isinstance(node, ast.Lambda) else node.body
    return function_parameter_names(node.args) | statement_shadowing_names(
        body
    )


def statement_shadowing_names(body: Iterable[ast.AST]) -> frozenset[str]:
    """Bindings and global declarations that hide enclosing locals.

    Example:
        >>> source = "local = 1\\nnonlocal captured\\ncaptured = 2"
        >>> body = ast.parse(source)
        >>> sorted(statement_shadowing_names(body.body))
        ['local']
    """
    nodes = tuple(_same_scope_nodes(body))
    local_names = _bound_names(nodes, _BOUND_NAME_READERS)
    declared_globals = frozenset(
        name
        for found in nodes
        if isinstance(found, ast.Global)
        for name in found.names
    )
    declared_nonlocals = frozenset(
        name
        for found in nodes
        if isinstance(found, ast.Nonlocal)
        for name in found.names
    )
    return (local_names | declared_globals) - declared_nonlocals


def statement_name_origins(
    body: Iterable[ast.stmt],
) -> dict[str, set[str | None]]:
    """Map names to possible import paths in one statement scope.

    A non-import binding or scope declaration adds None. Branches
    and rebindings contribute possibilities without execution order.

    Example:
        >>> source = "from typing import Annotated as Tag\\nTag = T"
        >>> tree = ast.parse(source)
        >>> statement_name_origins(tree.body)["Tag"] == {
        ...     "typing.Annotated", None
        ... }
        True
    """
    nodes = tuple(_same_scope_nodes(body))
    origins: dict[str, set[str | None]] = defaultdict(set)
    for name in _bound_names(nodes, _NON_IMPORT_READERS):
        origins[name].add(None)
    for node in nodes:
        for name, origin in _declared_origins(node):
            origins[name].add(origin)
    return origins


def _declared_origins(node: ast.AST) -> Iterable[tuple[str, str | None]]:
    """Read origins from imports and scope directives."""
    if isinstance(node, ast.Import):
        return ((_imported_name(alias), alias.name) for alias in node.names)
    if isinstance(node, ast.ImportFrom):
        module = "." * node.level + (node.module or "")
        separator = "." if node.module else ""
        return (
            (_imported_name(alias), f"{module}{separator}{alias.name}")
            for alias in node.names
        )
    if isinstance(node, (ast.Global, ast.Nonlocal)):
        return ((name, None) for name in node.names)
    return ()


def builtin_import_bindings(
    body: list[ast.stmt], arguments: ast.arguments | None = None
) -> dict[str, BuiltinBinding]:
    """Find direct built-in imports with no competing bindings.

    An import inside a branch may never run. Only imports directly in
    the scope introduce a known binding.

    Example:
        >>> source = "import builtins as std\\nstd = registry"
        >>> builtin_import_bindings(ast.parse(source).body)
        {}
    """
    imports = {
        name: origin
        for statement in body
        if isinstance(statement, (ast.Import, ast.ImportFrom))
        for name, origin in _declared_origins(statement)
        if origin is not None and origin in _BUILTIN_IMPORTS
    }
    if not imports:
        return {}
    competing = frozenset[str]()
    if arguments is not None:
        competing = function_parameter_names(arguments) | (
            _nested_external_writes(body, ast.Nonlocal)
        )
    origins = statement_name_origins(body)
    return {
        name: _BUILTIN_IMPORTS[origin]
        for name, origin in imports.items()
        if name not in competing and origins[name] == {origin}
    }


def module_builtin_bindings(tree: ast.Module) -> dict[str, BuiltinBinding]:
    """Find names that the module can resolve to Python's built-ins.

    Example:
        >>> source = "import builtins as std\\nisinstance = registry"
        >>> module_builtin_bindings(ast.parse(source))
        {'std': <BuiltinBinding.MODULE: 'module'>}
    """
    origins = statement_name_origins(tree.body)
    if "*" in origins:
        return {}
    bindings = builtin_import_bindings(tree.body)
    if ISINSTANCE not in origins:
        bindings[ISINSTANCE] = BuiltinBinding.ISINSTANCE
    rebound = _nested_external_writes(tree.body, ast.Global)
    return {
        name: binding
        for name, binding in bindings.items()
        if name not in rebound
    }


def _nested_external_writes(
    body: Iterable[ast.stmt],
    declaration: type[ast.Global] | type[ast.Nonlocal],
) -> frozenset[str]:
    """Names reassigned by a nested scope through a declaration."""
    return frozenset(
        name
        for root in body
        for node in ast.walk(root)
        if isinstance(
            node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        )
        for name in _external_writes(node.body, declaration)
    )


def _external_writes(
    body: list[ast.stmt], declaration: type[ast.Global] | type[ast.Nonlocal]
) -> frozenset[str]:
    """Names both declared external and bound in this scope."""
    nodes = tuple(_same_scope_nodes(body))
    external = frozenset(
        name
        for node in nodes
        if isinstance(node, declaration)
        for name in node.names
    )
    return external & _bound_names(nodes, _BOUND_NAME_READERS)


def comprehension_target_names(node: Comprehension) -> frozenset[str]:
    """Names bound by the for targets of the comprehension.

    Example:
        >>> node = ast.parse("[x for x, y in rows]", mode="eval").body
        >>> sorted(comprehension_target_names(node))
        ['x', 'y']
    """
    pending: list[ast.AST] = [
        generator.target for generator in node.generators
    ]
    names = set[str]()
    while pending:
        target = pending.pop()
        if isinstance(target, ast.Name):
            names.add(target.id)
            continue
        pending.extend(_unpacked_targets(target))
    return frozenset(names)


def _unpacked_targets(target: ast.AST) -> Iterable[ast.AST]:
    """Unpacking binds names in its elements, through any star."""
    if isinstance(target, (ast.Tuple, ast.List, ast.Starred)):
        return ast.iter_child_nodes(target)
    return ()


def module_hiding_names(tree: ast.Module) -> frozenset[str]:
    """The module-level names that hide an import of the same name.

    A class, an assignment, or a ``for``, ``with`` or ``except`` target
    at module level rebinds the name, also inside ``if`` or ``try``.
    The checker reads no statement order, so a rebinding hides the
    import even when it runs only on a fallback path. A comprehension
    target binds in the comprehension's own scope, so it hides nothing.

    Example:
        >>> source = (
        ...     "from u import A, f\\nclass A: pass\\n"
        ...     "def f(): x = 1\\nB = 2\\nC = [f for f in B]")
        >>> sorted(module_hiding_names(ast.parse(source)))
        ['A', 'B', 'C']
    """
    return _bound_names(_same_scope_nodes(tree.body), _MODULE_HIDING_READERS)
