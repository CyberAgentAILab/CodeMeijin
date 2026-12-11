"""Detect SMELL-H11: functions returning schema-keyed dicts.

Per the data-shapes guideline, a dict is for mappings whose keys are
runtime data; a fixed code-time key set (a schema) belongs in a record
type. Two signals identify a schema-keyed dict return, in precision
order:

A. The return annotation admits heterogeneous values — ``dict``,
   ``dict[str, object]``, or ``dict[str, Any]`` (``typing.Dict``
   spellings included). A homogeneous mapping annotation such as
   ``dict[str, int]`` never fires.
B. An unannotated function returns a dict literal whose keys are all
string
   literals (two or more) with syntactically mixed value types — the
   author wrote the schema out by hand.

Functions annotated with anything other than a weak dict (``TypedDict``
subclasses, ``NamedTuple`` classes, precise mappings) are trusted and
never fire signal B. Dicts built with runtime keys, or returned through
a variable the analysis cannot type, are invisible here — that judgment
stays with review, guided by docs/principles/data_shapes.md.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from python_quality_analysis.named_functions import collect_named_functions

# Bare receivers of a dict subscript in annotations, builtin and typing
# forms.
_DICT_TYPE_NAMES = frozenset({"dict", "Dict"})

# Value types that erase the per-key shape and thus signal schema keys.
_WEAK_VALUE_TYPE_NAMES = frozenset({"object", "Any"})

# Signal B needs at least this many hard-coded keys to call the dict a
# schema.
_MINIMUM_SCHEMA_KEYS = 2


@dataclass
class SchemaDictReturn:
    """One function returning a dict whose keys are a code-time
    schema."""

    function_name: str
    line: int
    signal: str


def find_file_schema_dict_returns(file_path: str) -> list[SchemaDictReturn]:
    """Parse a Python file and return its schema-dict returns in line
    order."""
    source = Path(file_path).read_text(encoding="utf-8")
    return find_schema_dict_returns(source, file_path)


def find_schema_dict_returns(
    source: str, file_path: str = "<source>"
) -> list[SchemaDictReturn]:
    """Return every schema-keyed dict return found in the source.

    Example:
        >>> source = "def build() -> dict[str, object]:\\n    return {}"
        >>> findings = find_schema_dict_returns(source)
        >>> [finding.function_name for finding in findings]
        ['build']
    """
    tree = ast.parse(source, filename=file_path)
    findings: list[SchemaDictReturn] = []
    for qualified_name, node in collect_named_functions(tree):
        findings.extend(_function_schema_dict_returns(qualified_name, node))
    return sorted(findings, key=lambda finding: finding.line)


def _function_schema_dict_returns(
    qualified_name: str, node: ast.FunctionDef | ast.AsyncFunctionDef
) -> list[SchemaDictReturn]:
    """Apply signal A, then signal B, to a single function."""
    weak_annotation_signal = _weak_dict_annotation_signal(node)
    if weak_annotation_signal is not None:
        return [
            SchemaDictReturn(
                qualified_name, node.lineno, weak_annotation_signal
            )
        ]
    if node.returns is not None:
        return []
    return [
        SchemaDictReturn(
            qualified_name,
            statement.lineno,
            "returns a dict literal with hard-coded string keys"
            " and mixed value types",
        )
        for statement in _own_return_statements(node)
        if statement.value is not None and _is_schema_literal(statement.value)
    ]


def _weak_dict_annotation_signal(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> str | None:
    """Signal A: a return annotation that erases the value shape.

    Example:
        >>> weak = ast.parse("def f() -> dict[str, object]: pass")
        >>> signal = _weak_dict_annotation_signal(weak.body[0])
        >>> print(signal)  # doctest: +NORMALIZE_WHITESPACE
        return annotation 'dict[str, object]' admits heterogeneous
        values
        >>> strict = ast.parse("def f() -> dict[str, int]: pass")
        >>> _weak_dict_annotation_signal(strict.body[0]) is None
        True
    """
    annotation = node.returns
    if annotation is None or not _is_weak_dict_annotation(annotation):
        return None
    return (
        f"return annotation '{ast.unparse(annotation)}'"
        " admits heterogeneous values"
    )


def _is_weak_dict_annotation(annotation: ast.expr) -> bool:
    """Check for bare ``dict`` or ``dict[..., object|Any]`` annotations.

    Example:
        >>> annotation = ast.parse("dict", mode="eval").body
        >>> _is_weak_dict_annotation(annotation)
        True
    """
    if _is_dict_type_name(annotation):
        return True
    if not isinstance(annotation, ast.Subscript):
        return False
    if not _is_dict_type_name(annotation.value):
        return False
    if (
        not isinstance(annotation.slice, ast.Tuple)
        or len(annotation.slice.elts) != 2
    ):
        return False
    return _is_weak_value_type(annotation.slice.elts[1])


def _is_dict_type_name(expression: ast.expr) -> bool:
    """Check whether the expression names the dict type itself.

    Example:
        >>> name = ast.parse("typing.Dict", mode="eval").body
        >>> _is_dict_type_name(name)
        True
    """
    if isinstance(expression, ast.Name):
        return expression.id in _DICT_TYPE_NAMES
    if isinstance(expression, ast.Attribute):
        return expression.attr in _DICT_TYPE_NAMES
    return False


def _is_weak_value_type(expression: ast.expr) -> bool:
    """Check whether an annotation's value type erases the per-key
    shape.

    Example:
        >>> _is_weak_value_type(ast.parse("object", mode="eval").body)
        True
        >>> _is_weak_value_type(ast.parse("int", mode="eval").body)
        False
    """
    if isinstance(expression, ast.Name):
        return expression.id in _WEAK_VALUE_TYPE_NAMES
    if isinstance(expression, ast.Attribute):
        return expression.attr in _WEAK_VALUE_TYPE_NAMES
    return False


def _own_return_statements(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> list[ast.Return]:
    """Collect the function's returns, excluding nested definitions'
    returns.

    Example:
        >>> body = "def f():\\n def g(): return {}\\n return 1"
        >>> len(_own_return_statements(ast.parse(body).body[0]))
        1
    """
    returns: list[ast.Return] = []
    pending: list[ast.AST] = list(ast.iter_child_nodes(node))
    while pending:
        child = pending.pop()
        if isinstance(
            child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            continue
        if isinstance(child, ast.Return):
            returns.append(child)
        pending.extend(ast.iter_child_nodes(child))
    return returns


def _is_schema_literal(expression: ast.expr) -> bool:
    """Signal B: a dict literal spelling out a schema in string-literal
    keys.

    Fires only when all keys are string literals (2+) and the values
    span more than one syntactic literal type — conservative on purpose,
    so counter seeds like ``{"error": 0, "warning": 0}`` never fire.

    Example:
        >>> schema = ast.parse("{'a': 'x', 'b': 3}", mode="eval")
        >>> _is_schema_literal(schema.body)
        True
        >>> counters = ast.parse(
        ...     "{'error': 0, 'warning': 0}", mode="eval")
        >>> _is_schema_literal(counters.body)
        False
    """
    if not isinstance(expression, ast.Dict):
        return False
    keys = expression.keys
    if len(keys) < _MINIMUM_SCHEMA_KEYS:
        return False
    if not all(_is_string_literal(key) for key in keys):
        return False
    concrete_buckets = {
        _value_type_bucket(value) for value in expression.values
    }
    return len(concrete_buckets - {None}) >= 2


def _is_string_literal(expression: ast.expr | None) -> bool:
    """Check whether a dict key is a plain string literal.

    Example:
        >>> _is_string_literal(ast.parse("'timeout'", mode="eval").body)
        True
    """
    return isinstance(expression, ast.Constant) and isinstance(
        expression.value, str
    )


def _value_type_bucket(expression: ast.expr) -> str | None:
    """Classify a value expression's syntactic type; None when
    unknowable.

    Example:
        >>> _value_type_bucket(ast.parse("3", mode="eval").body)
        'number'
        >>> name = ast.parse("some_name", mode="eval").body
        >>> _value_type_bucket(name) is None
        True
    """
    if isinstance(expression, ast.JoinedStr):
        return "string"
    if isinstance(expression, (ast.List, ast.Tuple, ast.Set)):
        return "sequence"
    if isinstance(expression, ast.Dict):
        return "dict"
    if not isinstance(expression, ast.Constant):
        return None
    return _constant_bucket(expression.value)


def _constant_bucket(value: object) -> str:
    """Name the bucket of a constant value; bools split from numbers.

    Example:
        >>> _constant_bucket(True)
        'bool'
        >>> _constant_bucket(2.5)
        'number'
    """
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    return "other-constant"
