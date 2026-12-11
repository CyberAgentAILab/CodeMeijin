"""Detect SMELL-M2: a function that dispatches on a parameter's type.

A function inspects a parameter's runtime type when it passes the
parameter to Python's built-in ``isinstance()``, or uses the parameter
as the subject of a ``match`` statement with a class pattern. The
parameter's annotation decides whether the inspection is allowed.
See docs/principles/function_design.md and
docs/principles/input_boundaries.md:

- No annotation, or ``Any``: reported.
- A union written out in the annotation, ``None`` aside: reported. The
  family the function dispatches over has no name, so it is two types,
  not one.
- ``object``: a parser at an input boundary. Reported when its return
  annotation is a union, ``None`` included, since a parser raises
  instead of returning nothing.
- Any other single name, ``| None`` aside: a variant of a named family.
  Reported when its return annotation is a union of more than one type
  besides ``None``.

Two parts of the rule are the reviewer's call, because the syntax
does not show them: whether a named family's members are variants of
one concept, and whether a parser replaces invalid input with a
default. ``return []`` after a failed type check hides an error in one
function and is the true answer in another. A dunder method takes the
signature the language gives it, and ``__eq__(self, other: object)``
returns ``False`` for another type by protocol, so dunder methods are
not held to the parser rules.
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Collection, Iterator, Mapping, Set
from dataclasses import dataclass
from enum import Enum
from itertools import chain
from pathlib import Path

from python_quality_analysis.name_bindings import (
    ISINSTANCE,
    BuiltinBinding,
    Comprehension,
    builtin_import_bindings,
    comprehension_target_names,
    function_annotations,
    function_definition_expressions,
    function_parameter_names,
    function_shadowing_names,
    module_builtin_bindings,
    statement_name_origins,
    statement_shadowing_names,
)
from python_quality_analysis.named_functions import (
    FunctionNode,
    collect_named_functions,
)

_UNTYPED_NAME = "Any"
_PARSER_INPUT_NAME = "object"
_UNION_NAME = "Union"
_OPTIONAL_NAME = "Optional"
_ANNOTATED_NAME = "Annotated"
_ANNOTATED_MODULES = frozenset({"typing", "typing_extensions"})
_ANNOTATED_IMPORTS = frozenset(
    f"{module}.{_ANNOTATED_NAME}" for module in _ANNOTATED_MODULES
)
_DEFERRED_ANNOTATIONS_VERSION = (3, 14)
_NONE_NAME = "None"
_DUNDER_AFFIX = "__"
_SINGLE_TYPE_COUNT = 1


class ParameterKind(Enum):
    """What an inspected parameter's annotation makes of the function.

    The value of a forbidden kind completes the sentence "parameter
    'x' ... and its type is inspected".
    """

    UNANNOTATED = "has no annotation"
    UNTYPED = "is annotated Any"
    WRITTEN_UNION = "is annotated with a union written out in place"
    PARSER_INPUT = "is a parser's uninspected input"
    FAMILY_MEMBER = "is a member of a named family"


_FORBIDDEN_KINDS = frozenset(
    {
        ParameterKind.UNANNOTATED,
        ParameterKind.UNTYPED,
        ParameterKind.WRITTEN_UNION,
    }
)


@dataclass(frozen=True)
class TypeDispatch:
    """One SMELL-M2 finding: where it is and which rule it breaks."""

    function_name: str
    line: int
    signal: str


@dataclass(frozen=True)
class InspectedParameter:
    """A parameter whose runtime type the function inspects."""

    name: str
    annotation: ast.expr | None
    kind: ParameterKind


def find_file_type_dispatches(file_path: str) -> list[TypeDispatch]:
    """Parse a Python file and return its type dispatches in line
    order."""
    source = Path(file_path).read_text(encoding="utf-8")
    return find_type_dispatches(source, file_path)


def find_type_dispatches(
    source: str, file_path: str = "<source>"
) -> list[TypeDispatch]:
    """Return every type dispatch found in the source.

    Example:
        >>> source = (
        ...     "def mean(values: list[float] | dict[str, float]):\\n"
        ...     "    if isinstance(values, dict):\\n"
        ...     "        return 0.0\\n"
        ...     "    return 1.0\\n")
        >>> [finding.function_name
        ...  for finding in find_type_dispatches(source)]
        ['mean']
    """
    tree = ast.parse(source, filename=file_path)
    annotated_names = _function_annotated_names(tree)
    builtin_calls = _builtin_calls(tree)
    findings = [
        finding
        for qualified_name, node in collect_named_functions(tree)
        for finding in function_type_dispatches(
            qualified_name,
            node,
            annotated_names.get(node, frozenset()),
            builtin_calls,
        )
    ]
    return sorted(findings, key=lambda finding: finding.line)


@dataclass(frozen=True)
class _AnnotatedScope:
    """Annotated spellings for signatures and for nested scopes."""

    visible: frozenset[str]
    captured: frozenset[str]


def _function_annotated_names(
    tree: ast.Module,
) -> dict[FunctionNode, frozenset[str]]:
    pending = list(_module_annotation_scopes(tree))
    by_function: dict[FunctionNode, frozenset[str]] = {}
    while pending:
        node, scope = pending.pop()
        pending.extend(_annotated_scope_children(node, scope, by_function))
    return by_function


def _module_annotation_scopes(
    tree: ast.Module,
) -> Iterator[tuple[ast.AST, _AnnotatedScope]]:
    origins = statement_name_origins(tree.body)
    captured = _scope_annotated_names(origins, frozenset())
    tracked_roots = {
        name
        for name, paths in origins.items()
        if paths & (_ANNOTATED_MODULES | _ANNOTATED_IMPORTS)
    }
    if (
        not tracked_roots
        or sys.version_info >= _DEFERRED_ANNOTATIONS_VERSION
        or _has_postponed_annotations(tree)
    ):
        scope = _AnnotatedScope(captured, captured)
        return ((statement, scope) for statement in tree.body)
    return _eager_module_scopes(tree.body, tracked_roots | {"*"}, captured)


def _has_postponed_annotations(tree: ast.Module) -> bool:
    return any(
        alias.name == "annotations"
        for statement in tree.body
        if isinstance(statement, ast.ImportFrom)
        if statement.module == "__future__" and statement.level == 0
        for alias in statement.names
    )


def _eager_module_scopes(
    body: list[ast.stmt], tracked_roots: set[str], captured: frozenset[str]
) -> Iterator[tuple[ast.AST, _AnnotatedScope]]:
    """Resolve eager signatures from preceding module statements."""
    preceding: dict[str, set[str | None]] = {}
    for statement in body:
        visible = _eager_signature_names(statement, preceding, captured)
        yield statement, _AnnotatedScope(visible, captured)
        _add_preceding_origins(statement, tracked_roots, preceding)


def _eager_signature_names(
    statement: ast.stmt,
    preceding: dict[str, set[str | None]],
    captured: frozenset[str],
) -> frozenset[str]:
    if not isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return captured
    if any(
        isinstance(annotation, ast.Constant)
        and isinstance(annotation.value, str)
        for annotation in function_annotations(statement)
    ):
        return captured
    return _scope_annotated_names(preceding, frozenset())


def _add_preceding_origins(
    statement: ast.stmt,
    tracked_roots: set[str],
    preceding: dict[str, set[str | None]],
) -> None:
    origins = statement_name_origins((statement,))
    for name in origins.keys() & tracked_roots:
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            preceding[name] = origins[name]
            continue
        preceding.setdefault(name, set()).update(origins[name])


def _annotated_scope_children(
    node: ast.AST,
    scope: _AnnotatedScope,
    by_function: dict[FunctionNode, frozenset[str]],
) -> Iterator[tuple[ast.AST, _AnnotatedScope]]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        by_function[node] = _without_roots(
            scope.visible, _type_parameter_names(node)
        )
        names = _function_body_annotated_names(node, scope.captured)
        return (
            (statement, _AnnotatedScope(names, names))
            for statement in node.body
        )
    if isinstance(node, ast.ClassDef):
        inherited = _without_roots(scope.captured, _type_parameter_names(node))
        names = _scope_annotated_names(
            statement_name_origins(node.body), inherited
        )
        # Methods can close over the implicit class cell.
        class_scope = _AnnotatedScope(
            names, _without_roots(inherited, {"__class__"})
        )
        return ((statement, class_scope) for statement in node.body)
    return ((child, scope) for child in ast.iter_child_nodes(node))


def _function_body_annotated_names(
    node: FunctionNode, captured: frozenset[str]
) -> frozenset[str]:
    shadowed = _type_parameter_names(node) | function_parameter_names(
        node.args
    )
    return _scope_annotated_names(
        statement_name_origins(node.body), _without_roots(captured, shadowed)
    )


def _scope_annotated_names(
    origins: dict[str, set[str | None]], inherited: frozenset[str]
) -> frozenset[str]:
    if "*" in origins:
        return frozenset()
    directly_imported = {
        name for name, paths in origins.items() if paths <= _ANNOTATED_IMPORTS
    }
    qualified = {
        f"{name}.{_ANNOTATED_NAME}"
        for name, paths in origins.items()
        if paths <= _ANNOTATED_MODULES
    }
    remaining = _without_roots(inherited, origins.keys())
    return remaining | directly_imported | qualified


def _without_roots(
    spellings: frozenset[str], shadowed: Set[str]
) -> frozenset[str]:
    return frozenset(
        spelling
        for spelling in spellings
        if spelling.partition(".")[0] not in shadowed
    )


def function_type_dispatches(
    qualified_name: str,
    node: FunctionNode,
    annotated_names: frozenset[str] = frozenset(),
    builtin_calls: frozenset[ast.Call] | None = None,
) -> list[TypeDispatch]:
    """Apply every M2 rule to one function.

    Example:
        >>> node = ast.parse(
        ...     "def area(shape: Shape) -> float:\\n"
        ...     "    if isinstance(shape, Circle):\\n"
        ...     "        return 1.0\\n"
        ...     "    return 2.0\\n").body[0]
        >>> function_type_dispatches("area", node)
        []
    """
    inspected = inspected_parameters(node, annotated_names, builtin_calls)
    located_signals = [
        *parameter_signals(node, inspected),
        *return_annotation_signals(node, inspected, annotated_names),
    ]
    return [
        TypeDispatch(qualified_name, line, signal)
        for line, signal in located_signals
    ]


def inspected_parameters(
    node: FunctionNode,
    annotated_names: frozenset[str] = frozenset(),
    builtin_calls: frozenset[ast.Call] | None = None,
) -> list[InspectedParameter]:
    """The parameters whose type the function inspects, classified.

    Example:
        >>> node = ast.parse(
        ...     "def f(a: object, b):\\n"
        ...     "    return isinstance(a, int)\\n").body[0]
        >>> [(found.name, found.kind.name)
        ...  for found in inspected_parameters(node)]
        [('a', 'PARSER_INPUT')]
    """
    arguments = node.args
    parameters = [
        *arguments.posonlyargs,
        *arguments.args,
        *arguments.kwonlyargs,
    ]
    parameter_names = frozenset(parameter.arg for parameter in parameters)
    if builtin_calls is None:
        module = ast.Module(body=[node], type_ignores=[])
        builtin_calls = _builtin_calls(module)
    inspected_names = _inspected_names(
        node.body, parameter_names, builtin_calls
    )
    return [
        InspectedParameter(
            parameter.arg,
            parameter.annotation,
            annotation_kind(parameter.annotation, annotated_names),
        )
        for parameter in parameters
        if parameter.arg in inspected_names
    ]


type _KnownNames = Mapping[str, BuiltinBinding | None]


@dataclass(frozen=True)
class _Scope:
    """Names visible here and inherited by child scopes.

    A binding is either a recognized built-in import or an inspected
    parameter (represented by None). Class locals are visible only in
    the class body.
    """

    visible: _KnownNames
    captured: _KnownNames


def _without(names: _KnownNames, hidden: Collection[str]) -> _KnownNames:
    """Keep bindings that a scope does not hide."""
    return {
        name: binding for name, binding in names.items() if name not in hidden
    }


def _builtin_calls(tree: ast.Module) -> frozenset[ast.Call]:
    """Find calls whose lexical bindings identify the built-in."""
    module = module_builtin_bindings(tree)
    return frozenset(
        node
        for node, scope in _scoped_nodes(tree.body, _Scope(module, module))
        if isinstance(node, ast.Call)
        and _is_builtin_isinstance(node.func, scope.visible)
    )


def _is_builtin_isinstance(callee: ast.expr, names: _KnownNames) -> bool:
    """Check the binding of a callable or of its module qualifier."""
    if isinstance(callee, ast.Name):
        return names.get(callee.id) is BuiltinBinding.ISINSTANCE
    if not isinstance(callee, ast.Attribute) or callee.attr != ISINSTANCE:
        return False
    receiver = callee.value
    return (
        isinstance(receiver, ast.Name)
        and names.get(receiver.id) is BuiltinBinding.MODULE
    )


def _inspected_names(
    body: list[ast.stmt],
    parameter_names: frozenset[str],
    builtin_calls: frozenset[ast.Call],
) -> set[str]:
    """Collect inspections of the original parameters."""
    if not parameter_names:
        return set()
    inspected: set[str] = set()
    parameters: _KnownNames = dict.fromkeys(parameter_names)
    for node, scope in _scoped_nodes(body, _Scope(parameters, parameters)):
        subjects = (
            _isinstance_subject(node, builtin_calls),
            _match_subject(node),
        )
        inspected.update(
            name
            for name in subjects
            if name is not None
            and name in scope.visible
            and scope.visible[name] is None
        )
    return inspected


def _scoped_nodes(
    body: list[ast.stmt], scope: _Scope
) -> Iterator[tuple[ast.AST, _Scope]]:
    """Walk syntax with the visible and captured names at each node."""
    pending: list[tuple[ast.AST, _Scope]] = [
        (statement, scope) for statement in body
    ]
    while pending:
        node, node_scope = pending.pop()
        yield node, node_scope
        pending.extend(_inspection_children(node, node_scope))


def _inspection_children(
    node: ast.AST, scope: _Scope
) -> Iterator[tuple[ast.AST, _Scope]]:
    """Select the scope in which each child is evaluated."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return _function_children(node, scope)
    if isinstance(node, ast.Lambda):
        body_names = _without(scope.captured, function_shadowing_names(node))
        return chain(
            ((expr, scope) for expr in function_definition_expressions(node)),
            ((node.body, _Scope(body_names, body_names)),),
        )
    if isinstance(node, Comprehension):
        return _comprehension_children(node, scope)
    if isinstance(node, ast.ClassDef):
        return _class_children(node, scope)
    return ((child, scope) for child in ast.iter_child_nodes(node))


def _function_children(
    node: FunctionNode, scope: _Scope
) -> Iterator[tuple[ast.AST, _Scope]]:
    """Use the defining scope for defaults and captures for the body."""
    annotations = function_annotations(node)
    type_names = _type_parameter_names(node)
    signature = _Scope(
        _without(scope.visible, type_names),
        _without(scope.captured, type_names),
    )
    inherited = _without(signature.captured, function_shadowing_names(node))
    body_names = {**inherited, **builtin_import_bindings(node.body, node.args)}
    body = _Scope(body_names, body_names)
    return chain(
        ((expr, scope) for expr in function_definition_expressions(node)),
        ((part, signature) for part in chain(node.type_params, annotations)),
        ((stmt, body) for stmt in node.body),
    )


def _type_parameter_names(
    node: FunctionNode | ast.ClassDef,
) -> frozenset[str]:
    """Names bound by a generic definition's type parameters."""
    return frozenset(
        parameter.name
        for parameter in node.type_params
        if isinstance(
            parameter, (ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple)
        )
    )


def _comprehension_children(
    node: Comprehension, scope: _Scope
) -> Iterator[tuple[ast.AST, _Scope]]:
    """Evaluate the first iterable before entering the comprehension."""
    first, *rest = node.generators
    names = _without(scope.captured, comprehension_target_names(node))
    inner = _Scope(names, names)
    results = (
        (node.key, node.value)
        if isinstance(node, ast.DictComp)
        else (node.elt,)
    )
    return chain(
        ((first.iter, scope),),
        (
            (child, inner)
            for child in chain((first.target,), first.ifs, rest, results)
        ),
    )


def _class_children(
    node: ast.ClassDef, scope: _Scope
) -> Iterator[tuple[ast.AST, _Scope]]:
    """Use class locals in the body while retaining outer captures."""
    type_names = _type_parameter_names(node)
    header = _Scope(
        _without(scope.visible, type_names),
        _without(scope.captured, type_names),
    )
    visible = _without(header.captured, statement_shadowing_names(node.body))
    # Nested scopes can close over the class's implicit __class__ cell.
    body = _Scope(visible, _without(header.captured, {"__class__"}))
    return chain(
        ((decorator, scope) for decorator in node.decorator_list),
        (
            (part, header)
            for part in chain(node.type_params, node.bases, node.keywords)
        ),
        _class_body_children(node.body, body),
    )


def _class_body_children(
    body: list[ast.stmt], scope: _Scope
) -> Iterator[tuple[ast.AST, _Scope]]:
    """Expose a class import only after its statement executes."""
    imports = builtin_import_bindings(body)
    visible = scope.visible
    for statement in body:
        yield statement, _Scope(visible, scope.captured)
        introduced = {
            name: binding
            for name, binding in builtin_import_bindings([statement]).items()
            if name in imports
        }
        visible = {**visible, **introduced}


def annotation_kind(
    annotation: ast.expr | None, annotated_names: frozenset[str] = frozenset()
) -> ParameterKind:
    """Classify a parameter annotation by what it allows.

    Example:
        >>> def kind(text):
        ...     return annotation_kind(
        ...         ast.parse(text, mode="eval").body).name
        >>> kind("list[int] | dict[str, int]")
        'WRITTEN_UNION'
        >>> kind("ast.expr | None")
        'FAMILY_MEMBER'
        >>> kind("object")
        'PARSER_INPUT'
        >>> kind("typing.Any")
        'UNTYPED'
    """
    if annotation is None:
        return ParameterKind.UNANNOTATED
    members = non_none_members(annotation, annotated_names)
    if len(members) > _SINGLE_TYPE_COUNT:
        return ParameterKind.WRITTEN_UNION
    return _single_type_kind({_terminal_name(member) for member in members})


def _single_type_kind(member_names: set[str]) -> ParameterKind:
    """Classify an annotation that names at most one type."""
    if _UNTYPED_NAME in member_names:
        return ParameterKind.UNTYPED
    if _PARSER_INPUT_NAME in member_names:
        return ParameterKind.PARSER_INPUT
    return ParameterKind.FAMILY_MEMBER


def parameter_signals(
    node: FunctionNode, inspected: list[InspectedParameter]
) -> list[tuple[int, str]]:
    """Report each inspected parameter whose annotation forbids it.

    Example:
        >>> node = ast.parse(
        ...     "def f(value):\\n"
        ...     "    return isinstance(value, int)\\n").body[0]
        >>> parameter_signals(node, inspected_parameters(node))[0][1]
        "parameter 'value' has no annotation and its type is inspected"
    """
    return [
        (node.lineno, _forbidden_parameter_signal(parameter))
        for parameter in inspected
        if parameter.kind in _FORBIDDEN_KINDS
    ]


def return_annotation_signals(
    node: FunctionNode,
    inspected: list[InspectedParameter],
    annotated_names: frozenset[str] = frozenset(),
) -> list[tuple[int, str]]:
    """Report a return annotation that gives the caller two contracts.

    A parser counts ``None`` as a second type; inspecting a family
    member does not.

    Example:
        >>> node = ast.parse(
        ...     "def parse(value: object) -> int | None:\\n"
        ...     "    return isinstance(value, int)\\n").body[0]
        >>> return_annotation_signals(
        ...     node, inspected_parameters(node))[0][1]
        "a parser returns 'int | None'; it returns one type or raises"
    """
    kinds = {parameter.kind for parameter in inspected}
    if node.returns is None:
        return []
    if _is_parser(node, kinds):
        return _parser_return_signals(
            node.lineno, node.returns, annotated_names
        )
    if ParameterKind.FAMILY_MEMBER in kinds:
        return _family_return_signals(
            node.lineno, node.returns, annotated_names
        )
    return []


def _parser_return_signals(
    line: int, returns: ast.expr, annotated_names: frozenset[str]
) -> list[tuple[int, str]]:
    """Report a parser return annotation naming more than one type,
    ``None`` counted."""
    if len(union_members(returns, annotated_names)) <= _SINGLE_TYPE_COUNT:
        return []
    returned = ast.unparse(returns)
    return [
        (line, f"a parser returns '{returned}'; it returns one type or raises")
    ]


def _family_return_signals(
    line: int, returns: ast.expr, annotated_names: frozenset[str]
) -> list[tuple[int, str]]:
    """Report a family member's return annotation naming more than one
    type besides ``None``."""
    if len(non_none_members(returns, annotated_names)) <= _SINGLE_TYPE_COUNT:
        return []
    returned = ast.unparse(returns)
    return [
        (
            line,
            f"returns '{returned}' after inspecting a variant; "
            "it returns one type, None aside",
        )
    ]


def union_members(
    annotation: ast.expr, annotated_names: frozenset[str] = frozenset()
) -> list[ast.expr]:
    """The types a union annotation names, ``None`` included.

    ``X | Y``, ``Union[X, Y]``, ``Optional[X]`` and a quoted annotation
    are read alike. A recognized Annotated exposes its first argument;
    other annotations are their own single member.

    Example:
        >>> def members(text):
        ...     annotation = ast.parse(text, mode="eval").body
        ...     return [ast.unparse(member)
        ...             for member in union_members(annotation)]
        >>> members("Optional[int]")
        ['int', 'None']
        >>> members("'str | bytes'")
        ['str', 'bytes']
    """
    if isinstance(annotation, ast.BinOp) and isinstance(
        annotation.op, ast.BitOr
    ):
        return [
            *union_members(annotation.left, annotated_names),
            *union_members(annotation.right, annotated_names),
        ]
    if isinstance(annotation, ast.Subscript):
        return _subscript_union_members(annotation, annotated_names)
    if isinstance(annotation, ast.Constant) and isinstance(
        annotation.value, str
    ):
        return _quoted_union_members(
            annotation, annotation.value, annotated_names
        )
    return [annotation]


def non_none_members(
    annotation: ast.expr, annotated_names: frozenset[str] = frozenset()
) -> list[ast.expr]:
    """The types a union annotation names, ``None`` left out.

    Example:
        >>> annotation = ast.parse("str | None", mode="eval").body
        >>> [ast.unparse(member)
        ...  for member in non_none_members(annotation)]
        ['str']
    """
    return [
        member
        for member in union_members(annotation, annotated_names)
        if not _is_none(member)
    ]


def _subscript_union_members(
    annotation: ast.Subscript, annotated_names: frozenset[str]
) -> list[ast.expr]:
    """Read subscripts that declare or wrap the union's members."""
    wrapped = _annotated_type(
        annotation.value, annotation.slice, annotated_names
    )
    if wrapped is not None:
        return union_members(wrapped, annotated_names)
    container_name = _terminal_name(annotation.value)
    if container_name not in (_UNION_NAME, _OPTIONAL_NAME):
        return [annotation]
    return _listed_union_members(
        annotation.slice, container_name, annotated_names
    )


def _listed_union_members(
    arguments: ast.expr, container_name: str, annotated_names: frozenset[str]
) -> list[ast.expr]:
    listed = (
        arguments.elts if isinstance(arguments, ast.Tuple) else [arguments]
    )
    members = [
        member
        for item in listed
        for member in union_members(item, annotated_names)
    ]
    if container_name == _OPTIONAL_NAME:
        return [*members, ast.Constant(value=None)]
    return members


def _annotated_type(
    wrapper: ast.expr, arguments: ast.expr, annotated_names: frozenset[str]
) -> ast.expr | None:
    if not isinstance(arguments, ast.Tuple) or len(arguments.elts) < 2:
        return None
    if _annotation_import_spelling(wrapper) in annotated_names:
        return arguments.elts[0]
    return None


def _annotation_import_spelling(wrapper: ast.expr) -> str:
    """Read a direct import name or a member of an imported module."""
    match wrapper:
        case ast.Name(id=name):
            return name
        case ast.Attribute(value=ast.Name(id=module), attr=member):
            return f"{module}.{member}"
    return ""


def _quoted_union_members(
    annotation: ast.Constant, quoted: str, annotated_names: frozenset[str]
) -> list[ast.expr]:
    """Members of a forward reference written as a string.

    A string that is not an expression is one opaque member.
    """
    try:
        parsed = ast.parse(quoted, mode="eval")
    except SyntaxError:
        return [annotation]
    return union_members(parsed.body, annotated_names)


def _is_none(member: ast.expr) -> bool:
    """Whether an annotation member is ``None``."""
    if isinstance(member, ast.Constant):
        return member.value is None
    return isinstance(member, ast.Name) and member.id == _NONE_NAME


def _terminal_name(expression: ast.expr) -> str:
    """The last name of a dotted reference: ``Any`` for ``typing.Any``.

    Anything that is not a name or an attribute has no name.
    """
    if isinstance(expression, ast.Name):
        return expression.id
    if isinstance(expression, ast.Attribute):
        return expression.attr
    return ""


def _isinstance_subject(
    node: ast.AST, builtin_calls: frozenset[ast.Call]
) -> str | None:
    """The name ``isinstance(name, ...)`` inspects, or None."""
    if not isinstance(node, ast.Call) or node not in builtin_calls:
        return None
    if not node.args:
        return None
    subject = node.args[0]
    if not isinstance(subject, ast.Name):
        return None
    return subject.id


def _match_subject(node: ast.AST) -> str | None:
    """The name a ``match`` inspects by class pattern, or None."""
    if not isinstance(node, ast.Match):
        return None
    if not isinstance(node.subject, ast.Name):
        return None
    if not any(_is_class_pattern(case.pattern) for case in node.cases):
        return None
    return node.subject.id


def _is_class_pattern(pattern: ast.pattern) -> bool:
    """Whether a case pattern tests the subject's class itself.

    ``case Circle()`` does; ``case [Circle()]`` tests the elements of a
    sequence, not the subject.
    """
    if isinstance(pattern, ast.MatchAs) and pattern.pattern is not None:
        return _is_class_pattern(pattern.pattern)
    if isinstance(pattern, ast.MatchOr):
        return any(_is_class_pattern(option) for option in pattern.patterns)
    return isinstance(pattern, ast.MatchClass)


def _is_parser(node: FunctionNode, kinds: set[ParameterKind]) -> bool:
    """Whether the parser rules apply to the function."""
    is_dunder = node.name.startswith(_DUNDER_AFFIX) and node.name.endswith(
        _DUNDER_AFFIX
    )
    return ParameterKind.PARSER_INPUT in kinds and not is_dunder


def _forbidden_parameter_signal(parameter: InspectedParameter) -> str:
    """The finding text for a parameter whose annotation forbids
    inspecting it."""
    subject = f"parameter '{parameter.name}' {parameter.kind.value}"
    if parameter.kind is not ParameterKind.WRITTEN_UNION:
        return f"{subject} and its type is inspected"
    written = ast.unparse(parameter.annotation or ast.Constant(None))
    return f"{subject} ('{written}') and its type is inspected"
