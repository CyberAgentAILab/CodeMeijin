"""Detect SMELL-C3: class members assigned or mutated outside
``__init__``.

Per the guidelines a member variable must be constant — set once at
construction and never modified — so that every method stays
referentially transparent with respect to the instance. This module
finds each statement that breaks the rule:

- reassignment:         ``self.value = ...``
- item assignment:      ``self.settings["key"] = ...``
- augmented assignment: ``self.count += 1``
- deletion:             ``del self.entries``
- mutating call:        ``self.items.append(...)``

Receiver detection is by name (``self``/``cls``), mirroring the SMELL-H1
parameter-count policy, so classmethod ``cls`` mutations are caught and
staticmethods are never misread as having a receiver. ``__init__`` and
``__post_init__`` are the construction phase and therefore exempt.
Mutation through an alias (``cache = self._cache; cache[key] = value``)
is invisible to this per-statement analysis.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

# Assigning members there is construction, not mutation of existing
# state.
_CONSTRUCTOR_METHOD_NAMES = frozenset({"__init__", "__post_init__"})

# Names bound implicitly at call time; writes through them hit shared
# state.
_RECEIVER_NAMES = frozenset({"self", "cls"})

# In-place modifiers of the stdlib containers (list, dict, set, deque);
# calling one on a member mutates instance state without any assignment.
_MUTATING_METHOD_NAMES = frozenset(
    {
        "add",
        "append",
        "appendleft",
        "clear",
        "discard",
        "extend",
        "extendleft",
        "insert",
        "pop",
        "popitem",
        "popleft",
        "remove",
        "reverse",
        "setdefault",
        "sort",
        "update",
    }
)


@dataclass
class MemberMutation:
    """One statement that assigns or mutates a member outside
    construction."""

    class_name: str
    method_name: str
    member_name: str
    mutation_kind: str
    line: int


def find_file_member_mutations(file_path: str) -> list[MemberMutation]:
    """Parse a Python file and return its member mutations in line
    order."""
    source = Path(file_path).read_text(encoding="utf-8")
    return find_member_mutations(source, file_path)


def find_member_mutations(
    source: str, file_path: str = "<source>"
) -> list[MemberMutation]:
    """Return every member mutation outside a constructor, in line
    order.

    Example:
        >>> source = '''
        ... class Processor:
        ...     def __init__(self):
        ...         self.result = None
        ...     def load(self, path):
        ...         self.result = path
        ... '''
        >>> [mutation.member_name for mutation in find_member_mutations(
        ...     source)]
        ['result']
    """
    tree = ast.parse(source, filename=file_path)
    mutations: list[MemberMutation] = []
    for class_node in _collect_class_definitions(tree):
        mutations.extend(_class_member_mutations(class_node))
    return sorted(mutations, key=lambda mutation: mutation.line)


def _collect_class_definitions(tree: ast.AST) -> list[ast.ClassDef]:
    """Collect every class definition in the tree, however deeply
    nested.

    Example:
        >>> [c.name for c in _collect_class_definitions(
        ...     ast.parse("class A: pass"))]
        ['A']
    """
    return [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]


def _class_member_mutations(class_node: ast.ClassDef) -> list[MemberMutation]:
    """Collect the member mutations of every non-constructor method."""
    mutations: list[MemberMutation] = []
    for method in _collect_checked_methods(class_node):
        mutations.extend(_method_member_mutations(class_node.name, method))
    return mutations


def _collect_checked_methods(
    class_node: ast.ClassDef,
) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Return the class's directly defined methods, minus constructors.

    Example:
        >>> tree = ast.parse(
        ...     "class A:\\n def __init__(self): pass\\n"
        ...     " def go(self): pass")
        >>> [m.name for m in _collect_checked_methods(tree.body[0])]
        ['go']
    """
    return [
        node
        for node in class_node.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name not in _CONSTRUCTOR_METHOD_NAMES
    ]


def _method_member_mutations(
    class_name: str, method: ast.FunctionDef | ast.AsyncFunctionDef
) -> list[MemberMutation]:
    """Classify each statement in the method body that writes to a
    member."""
    mutations: list[MemberMutation] = []
    for node in _collect_method_nodes(method):
        classified = _classify_mutation(node)
        if classified is None:
            continue
        member_name, mutation_kind = classified
        mutations.append(
            MemberMutation(
                class_name,
                method.name,
                member_name,
                mutation_kind,
                node.lineno,
            )
        )
    return mutations


def _collect_method_nodes(
    method: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[ast.stmt | ast.expr]:
    """Collect the method's AST nodes without descending into nested
    classes.

    A nested class's methods have their own receiver, so their writes
    belong to that class (picked up separately), not to the enclosing
    method.

    Example:
        >>> method = ast.parse("def go(self):\\n self.x = 1").body[0]
        >>> any(
        ...     isinstance(n, ast.Assign)
        ...     for n in _collect_method_nodes(method))
        True
    """
    collected: list[ast.stmt | ast.expr] = []
    pending: list[ast.AST] = list(ast.iter_child_nodes(method))
    while pending:
        node = pending.pop()
        if isinstance(node, ast.ClassDef):
            continue
        if isinstance(node, (ast.stmt, ast.expr)):
            collected.append(node)
        pending.extend(ast.iter_child_nodes(node))
    return collected


def _classify_mutation(node: ast.AST) -> tuple[str, str] | None:
    """Return (member name, mutation kind) if the node writes to a
    member.

    Matched rather than looked up by type, because one arm needs a
    guard: a bare annotation such as ``self.total: int`` declares a
    member without writing to one, so only an annotated assignment
    carrying a value counts.

    Example:
        >>> _classify_mutation(ast.parse("self.x = 1").body[0])
        ('x', 'reassignment')
        >>> _classify_mutation(
        ...     ast.parse("self.x.append(1)").body[0].value)
        ('x', "mutating call '.append()'")
        >>> _classify_mutation(
        ...     ast.parse("self.total: int").body[0]) is None
        True
    """
    match node:
        case ast.Assign(targets=targets):
            return _first_target_mutation(targets)
        case ast.AnnAssign(target=target, value=value) if value is not None:
            return _target_mutation(target)
        case ast.AugAssign(target=target):
            return _augmented_mutation(target)
        case ast.Delete(targets=targets):
            return _deletion_mutation(targets)
        case ast.Call():
            return _mutating_call(node)
        case _:
            return None


def _first_target_mutation(targets: list[ast.expr]) -> tuple[str, str] | None:
    """Return the first assignment target that writes to a member.

    Example:
        >>> _first_target_mutation(
        ...     ast.parse("a, self.b = 1, 2").body[0].targets)
        ('b', 'reassignment')
    """
    for target in targets:
        mutation = _target_mutation(target)
        if mutation is not None:
            return mutation
    return None


def _target_mutation(target: ast.expr) -> tuple[str, str] | None:
    """Classify a single assignment target against the receiver's
    members.

    Example:
        >>> _target_mutation(
        ...     ast.parse("self.settings['k'] = 1").body[0].targets[0])
        ('settings', 'item assignment')
    """
    if isinstance(target, (ast.Tuple, ast.List)):
        return _first_target_mutation(list(target.elts))
    if isinstance(target, ast.Starred):
        return _target_mutation(target.value)
    if isinstance(target, ast.Subscript):
        member_name = _root_member_name(target.value)
        return (member_name, "item assignment") if member_name else None
    member_name = _root_member_name(target)
    return (member_name, "reassignment") if member_name else None


def _augmented_mutation(target: ast.expr) -> tuple[str, str] | None:
    """Classify an augmented-assignment target (``self.count += 1``).

    Example:
        >>> _augmented_mutation(
        ...     ast.parse("self.count += 1").body[0].target)
        ('count', 'augmented assignment')
    """
    member_name = _root_member_name(target)
    return (member_name, "augmented assignment") if member_name else None


def _deletion_mutation(targets: list[ast.expr]) -> tuple[str, str] | None:
    """Classify a ``del`` statement touching a member.

    Example:
        >>> _deletion_mutation(
        ...     ast.parse("del self.cache['k']").body[0].targets)
        ('cache', 'deletion')
    """
    for target in targets:
        member_name = _root_member_name(target)
        if member_name is not None:
            return (member_name, "deletion")
    return None


def _mutating_call(node: ast.Call) -> tuple[str, str] | None:
    """Classify a call to an in-place container method on a member.

    Example:
        >>> _mutating_call(
        ...     ast.parse("self.items.append(1)",
        ...               mode="exec").body[0].value)
        ('items', "mutating call '.append()'")
    """
    function = node.func
    if not isinstance(function, ast.Attribute):
        return None
    if function.attr not in _MUTATING_METHOD_NAMES:
        return None
    member_name = _root_member_name(function.value)
    if member_name is None:
        return None
    return (member_name, f"mutating call '.{function.attr}()'")


def _is_read_off_the_receiver(expression: ast.Attribute) -> bool:
    """Whether an attribute is taken directly off `self` or `cls`.

    Example:
        >>> _is_read_off_the_receiver(
        ...     ast.parse("self.a", mode="eval").body)
        True
        >>> _is_read_off_the_receiver(
        ...     ast.parse("other.a", mode="eval").body)
        False
    """
    return (
        isinstance(expression.value, ast.Name)
        and expression.value.id in _RECEIVER_NAMES
    )


def _root_member_name(expression: ast.expr) -> str | None:
    """Return the member name an attribute/subscript chain is rooted at.

    Example:
        >>> _root_member_name(
        ...     ast.parse("self.a.b['k']", mode="eval").body)
        'a'
        >>> _root_member_name(
        ...     ast.parse("other.a", mode="eval").body) is None
        True
    """
    if isinstance(expression, ast.Attribute):
        if _is_read_off_the_receiver(expression):
            return expression.attr
        return _root_member_name(expression.value)
    if isinstance(expression, ast.Subscript):
        return _root_member_name(expression.value)
    return None
