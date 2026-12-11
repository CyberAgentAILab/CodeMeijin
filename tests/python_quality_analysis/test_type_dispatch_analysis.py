"""Decision table for the SMELL-M2 type-dispatch detector.

Each row is one function and whether the detector reports it. The
verdicts come from the rule in docs/principles/function_design.md
("Accept Specific Types") and docs/smells/SMELL-M2.md, not from running
the detector: a parameter whose type is inspected must be annotated
``object`` (a parser) or with one name for a family of variants,
``| None`` aside; a parser returns one type, ``None`` counted; a
family member returns one type, ``None`` aside.
"""

import sys
from pathlib import Path
from textwrap import dedent, indent

import pytest

from python_quality_analysis.type_dispatch_analysis import (
    find_file_type_dispatches,
    find_type_dispatches,
)

REPORTED = True
ALLOWED = False

DECISION_TABLE = [
    (
        "unannotated parameter",
        """
        def mean(values):
            if isinstance(values, dict):
                return 0.0
            return 1.0
        """,
        REPORTED,
    ),
    (
        "parameter annotated Any",
        """
        def mean(values: Any) -> float:
            return 1.0 if isinstance(values, list) else 0.0
        """,
        REPORTED,
    ),
    (
        "parameter annotated typing.Any",
        """
        def mean(values: typing.Any) -> float:
            return 1.0 if isinstance(values, list) else 0.0
        """,
        REPORTED,
    ),
    (
        "union written out with |",
        """
        def mean(values: list[float] | dict[str, float]) -> float:
            if isinstance(values, dict):
                return 0.0
            return 1.0
        """,
        REPORTED,
    ),
    (
        "union written out with Union[]",
        """
        def mean(values: Union[list[float], dict[str, float]]) -> float:
            return 1.0 if isinstance(values, list) else 0.0
        """,
        REPORTED,
    ),
    (
        "union written out as a quoted annotation",
        """
        def mean(values: "list[float] | dict[str, float]") -> float:
            return 1.0 if isinstance(values, list) else 0.0
        """,
        REPORTED,
    ),
    (
        "union written out, matched by class pattern",
        """
        def area(shape: Circle | Square) -> float:
            match shape:
                case Circle():
                    return 1.0
                case Square():
                    return 2.0
        """,
        REPORTED,
    ),
    (
        "named alias of a union, matched by class pattern",
        """
        def area(shape: Shape) -> float:
            match shape:
                case Circle():
                    return 1.0
                case Square():
                    return 2.0
        """,
        ALLOWED,
    ),
    (
        "base class of a family, dotted name",
        """
        def count(statement: ast.stmt) -> int:
            if isinstance(statement, ast.If):
                return 2
            return 1
        """,
        ALLOWED,
    ),
    (
        "family member with | None, parameter and return",
        """
        def name_of(node: ast.expr | None) -> str | None:
            if isinstance(node, ast.Name):
                return node.id
            return None
        """,
        ALLOWED,
    ),
    (
        "family member with Optional[] parameter",
        """
        def name_of(node: Optional[ast.expr]) -> str:
            return "name" if isinstance(node, ast.Name) else ""
        """,
        ALLOWED,
    ),
    (
        "family member returning two types besides None",
        """
        def describe(node: ast.expr) -> int | str:
            if isinstance(node, ast.Name):
                return node.id
            return 0
        """,
        REPORTED,
    ),
    (
        "parser returning one type or raising",
        """
        def parse_port(value: object) -> int:
            if not isinstance(value, int):
                raise ValueError(value)
            return value
        """,
        ALLOWED,
    ),
    (
        "parser returning a union",
        """
        def parse_id(value: object) -> int | str:
            if isinstance(value, int):
                return value
            raise ValueError(value)
        """,
        REPORTED,
    ),
    (
        "parser returning Optional",
        """
        def parse_port(value: object) -> Optional[int]:
            if isinstance(value, int):
                return value
            raise ValueError(value)
        """,
        REPORTED,
    ),
    (
        "parser input with | None",
        """
        def parse_port(value: object | None) -> int:
            if isinstance(value, int):
                return value
            raise ValueError(value)
        """,
        ALLOWED,
    ),
    (
        "dunder method answers a protocol with two types",
        """
        class Point:
            def __eq__(self, other: object) -> bool | NotImplementedType:
                if not isinstance(other, Point):
                    return NotImplemented
                return True
        """,
        ALLOWED,
    ),
    (
        "type of a local variable, not a parameter",
        """
        def first(rows: list[object]) -> str:
            row = rows[0]
            return row if isinstance(row, str) else ""
        """,
        ALLOWED,
    ),
    (
        "attribute of a parameter, not the parameter",
        """
        def is_text(node: ast.Constant) -> bool:
            return isinstance(node.value, str)
        """,
        ALLOWED,
    ),
    (
        "sequence pattern tests elements, not the subject",
        """
        def first_circle(shapes) -> bool:
            match shapes:
                case [Circle(), *_]:
                    return True
            return False
        """,
        ALLOWED,
    ),
]


@pytest.mark.parametrize(
    ("source", "is_reported"),
    [(source, is_reported) for _, source, is_reported in DECISION_TABLE],
    ids=[case for case, _, _ in DECISION_TABLE],
)
def test_decision_table(source: str, is_reported: bool) -> None:
    findings = find_type_dispatches(dedent(source))
    assert bool(findings) is is_reported


@pytest.mark.parametrize("module", ["typing", "typing_extensions"])
@pytest.mark.parametrize(
    ("import_statement", "wrapper"),
    [
        ("import {module}", "{module}.Annotated"),
        ("import {module} as types", "types.Annotated"),
        ("from {module} import Annotated", "Annotated"),
        ("from {module} import Annotated as WithMetadata", "WithMetadata"),
    ],
)
@pytest.mark.parametrize("annotation", ["{type}", "{wrapper}[{type}, 'tag']"])
def test_annotated_preserves_m2_verdicts(
    module: str, import_statement: str, wrapper: str, annotation: str
) -> None:
    annotation_template = annotation.replace(
        "{wrapper}", wrapper.format(module=module)
    )
    functions = dedent("""
        def dispatch(value: {union}) -> str:
            return str(value) if isinstance(value, int) else value

        def parse(value: {parser_input}) -> {union}:
            if isinstance(value, int):
                return value
            raise ValueError(value)

        def line(node: ast.expr) -> {nullable}:
            return node.lineno if isinstance(node, ast.Name) else None
    """).format(
        union=annotation_template.format(type="int | str"),
        parser_input=annotation_template.format(type="object"),
        nullable=annotation_template.format(type="int | None"),
    )
    source = import_statement.format(module=module) + "\n" + functions
    findings = find_type_dispatches(source)
    assert [finding.function_name for finding in findings] == [
        "dispatch",
        "parse",
    ]
    assert "a parser returns" in findings[1].signal


def test_annotated_in_quoted_annotation_and_inside_union() -> None:
    source = """
    from typing import Annotated

    def parse(value: "Annotated['object', 'input']") -> (
        "Annotated[Annotated[int, 'inner'], str] | str"
    ):
        if isinstance(value, int):
            return value
        raise ValueError(value)

    def load(value: object) -> Annotated[int, str, float]:
        if isinstance(value, int):
            return value
        raise ValueError(value)
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "parse"
    assert "a parser returns" in finding.signal


def test_user_defined_annotated_keeps_its_meaning() -> None:
    source = """
    import typing as types
    from typing import Annotated

    class Annotated[T, Metadata]:
        pass

    def dispatch(value: Annotated[int | str, str]) -> str:
        return str(value) if isinstance(value, int) else ""

    class Custom:
        class types:
            class Annotated[T, Metadata]:
                pass

        def dispatch(self, value: types.Annotated[int | str, str]) -> str:
            return str(value) if isinstance(value, int) else ""

        def enclosing(self) -> None:
            def dispatch(value: types.Annotated[int | str, str]) -> str:
                return str(value) if isinstance(value, int) else value
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "Custom.enclosing.dispatch"


def test_method_body_uses_class_cell_for_annotated_reference() -> None:
    source = """
    import typing as __class__

    class Owner:
        class Annotated[Value, Metadata]:
            pass

        def method(self, value: __class__.Annotated[int | str, str]) -> str:
            return str(value) if isinstance(value, int) else value

        def enclosing(self):
            def dispatch(value: __class__.Annotated[int | str, str]) -> str:
                return str(value) if isinstance(value, int) else ""

            return dispatch
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "Owner.method"


def test_complex_subscript_base_does_not_abort_m2_analysis() -> None:
    expression = " + ".join(["1"] * 1_500)
    source = f"""
    from typing import Annotated

    def factory(value: int):
        return dict

    def mapping(value: factory({expression})[int, str]) -> int:
        return 1 if isinstance(value, dict) else 0

    def dispatch(value: Annotated[int | str, "tag"]) -> str:
        return str(value) if isinstance(value, int) else value
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "dispatch"


def test_annotated_imported_in_enclosing_function() -> None:
    source = """
    def outer():
        try:
            from typing import Annotated as Tag
        except ImportError:
            from typing_extensions import Annotated as Tag

        def dispatch(value: Tag[int | str, 'tag']) -> str:
            return str(value) if isinstance(value, int) else value

        def shadowed(Tag):
            def dispatch(value: Tag[int | str, 'tag']) -> str:
                return str(value) if isinstance(value, int) else value
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "outer.dispatch"


@pytest.mark.parametrize(
    "annotation",
    [
        "Annotated[Annotated[int | str, 'inner'], 'outer']",
        "Optional[Annotated[int | str, 'tag']]",
    ],
)
def test_annotated_exposes_union_inside_nested_types(annotation: str) -> None:
    source = f"""
    from typing import Annotated, Optional

    def dispatch(value: {annotation}) -> str:
        return str(value) if isinstance(value, int) else ""
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "dispatch"
    assert "union written out in place" in finding.signal


def test_annotated_preserves_any_parameter_warning() -> None:
    source = """
    from typing import Annotated, Any

    def dispatch(value: Annotated[Any, "tag"]) -> str:
        return str(value) if isinstance(value, int) else ""
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "dispatch"
    assert "is annotated Any" in finding.signal


def test_annotated_parser_return_still_counts_none() -> None:
    source = """
    from typing import Annotated

    def parse(value: object) -> Annotated[int | None, "tag"]:
        return value if isinstance(value, int) else None
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "parse"
    assert "a parser returns" in finding.signal


@pytest.mark.parametrize(
    ("future_import", "annotation", "expected_findings"),
    [
        pytest.param(
            "",
            'Tag[int | str, "tag"]',
            ["dispatch"],
            marks=pytest.mark.skipif(
                sys.version_info >= (3, 14),
                reason="Python 3.14 defers evaluation of annotations",
            ),
            id="evaluated-at-definition",
        ),
        pytest.param(
            "from __future__ import annotations\n",
            'Tag[int | str, "tag"]',
            [],
            id="future-import",
        ),
        pytest.param(
            "",
            """'Tag[int | str, "tag"]'""",
            [],
            id="quoted-annotation",
        ),
    ],
)
def test_later_module_rebinding_respects_annotation_evaluation(
    future_import: str, annotation: str, expected_findings: list[str]
) -> None:
    source = f"""
    from typing import Annotated as Tag

    def dispatch(value: {annotation}) -> str:
        return str(value) if isinstance(value, int) else ""

    class Tag[Value, Metadata]:
        pass

    def uses_custom_type(value: Tag[int | str, str]) -> str:
        return str(value) if isinstance(value, int) else ""
    """
    findings = find_type_dispatches(future_import + dedent(source))
    assert [finding.function_name for finding in findings] == expected_findings


def test_finding_names_the_parameter_and_its_annotation() -> None:
    source = """
    def mean(values: list[float] | dict[str, float]) -> float:
        return 1.0 if isinstance(values, list) else 0.0
    """
    [finding] = find_type_dispatches(dedent(source))
    assert "'values'" in finding.signal
    assert "list[float] | dict[str, float]" in finding.signal


def test_method_reported_with_class_qualification() -> None:
    source = """
    class Statistics:
        def mean(self, values) -> float:
            return 1.0 if isinstance(values, list) else 0.0
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "Statistics.mean"
    assert finding.line == 3


def test_nested_parser_parameter_does_not_inspect_outer_parameter() -> None:
    source = """
    def outer(value):
        def inner(value: object) -> int:
            if isinstance(value, int):
                return value
            raise ValueError(value)

        return inner(value)
    """
    assert find_type_dispatches(dedent(source)) == []


def test_nested_local_does_not_inspect_outer_parameter() -> None:
    source = """
    def outer(value):
        async def inner():
            value = 1
            match value:
                case int():
                    return True
            return False

        return inner
    """
    assert find_type_dispatches(dedent(source)) == []


def test_nested_global_does_not_inspect_outer_parameter() -> None:
    source = """
    def outer(value):
        def inner():
            global value
            return isinstance(value, int)

        return inner()
    """
    assert find_type_dispatches(dedent(source)) == []


def test_nested_inspection_is_reported_on_its_parameter_owner() -> None:
    source = """
    def outer(captured, shadowed):
        def inner(shadowed):
            nonlocal captured
            captured = captured or 0
            return isinstance(captured, int) and isinstance(shadowed, int)

        return inner(shadowed)
    """
    outer, inner = find_type_dispatches(dedent(source))
    assert outer.function_name == "outer"
    assert "'captured'" in outer.signal
    assert inner.function_name == "outer.inner"
    assert "'shadowed'" in inner.signal


def test_nested_default_inspects_outer_parameter() -> None:
    source = """
    def outer(value):
        def inner(value: bool = isinstance(value, int)) -> bool:
            return value

        return inner()
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "outer"


def test_nested_default_can_bind_a_local_in_its_enclosing_function() -> None:
    source = """
    def outer(value):
        def inner():
            def helper(arg=(value := 1)):
                return arg
            return isinstance(value, int)
        return inner()
    """
    assert find_type_dispatches(dedent(source)) == []


def test_nested_generic_type_parameter_shadows_outer_parameter() -> None:
    source = """
    def outer(value):
        def inner[value](arg: isinstance(value, int)):
            return isinstance(value, int)
        return inner
    """
    assert find_type_dispatches(dedent(source)) == []


def test_nested_inspection_after_deep_expression() -> None:
    expression = " + ".join(["1"] * 1500)
    source = f"""
    def outer(value):
        def inner():
            total = {expression}
            return isinstance(value, int) and total > 0
        return inner()
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "outer"


SCOPE_CASES = [
    pytest.param(
        "return [isinstance(value, int) for value in (1, 2)]",
        [],
        id="list-comprehension-target",
    ),
    pytest.param(
        "return {isinstance(value, int) for _, value in ((0, 1),)}",
        [],
        id="set-comprehension-unpacking",
    ),
    pytest.param(
        "return {value: isinstance(value, int) for value in (1, 2)}",
        [],
        id="dictionary-comprehension-target",
    ),
    pytest.param(
        "return (isinstance(value, int) for value in (1, 2))",
        [],
        id="generator-expression-target",
    ),
    pytest.param(
        "return [value for value in (isinstance(value, int),)]",
        ["outer"],
        id="comprehension-first-iterable",
    ),
    pytest.param(
        "return [1 for item in (0,) for value in (isinstance(value, int),)]",
        [],
        id="comprehension-later-iterable",
    ),
    pytest.param(
        "return [item for item in (0,) if isinstance(value, int)]",
        ["outer"],
        id="comprehension-capture",
    ),
    pytest.param(
        """
        def inner():
            values = [(value := item) for item in (0,)]
            return values, isinstance(value, int)
        return inner()
        """,
        [],
        id="comprehension-assignment-expression-binds-in-inner",
    ),
    pytest.param(
        "return lambda value: isinstance(value, int)",
        [],
        id="lambda-parameter",
    ),
    pytest.param(
        "return lambda: ((value := 1), isinstance(value, int))",
        [],
        id="lambda-local",
    ),
    pytest.param(
        "return lambda value=isinstance(value, int): value",
        ["outer"],
        id="lambda-default",
    ),
    pytest.param(
        "return lambda: isinstance(value, int)",
        ["outer"],
        id="lambda-capture",
    ),
    pytest.param(
        """
        class Inner:
            value = 1
            is_integer = isinstance(value, int)
        return Inner
        """,
        [],
        id="class-local",
    ),
    pytest.param(
        """
        class Inner:
            value = 1
            def method(self, flag=isinstance(value, int)):
                return flag
        return Inner
        """,
        [],
        id="method-default-reads-class-local",
    ),
    pytest.param(
        """
        class Inner:
            value = 1
            def method(self):
                return isinstance(value, int)
        return Inner
        """,
        ["outer"],
        id="method-captures-outer-parameter",
    ),
    pytest.param(
        """
        class Inner:
            value = 1
            flags = [isinstance(value, int) for item in (1,)]
        return Inner
        """,
        ["outer"],
        id="class-comprehension-captures-outer-parameter",
    ),
    pytest.param(
        """
        class Inner:
            value = 1
            flags = [flag for flag in (isinstance(value, int),)]
        return Inner
        """,
        [],
        id="class-comprehension-first-iterable-reads-class-local",
    ),
    pytest.param(
        """
        class Inner:
            global value
            is_integer = isinstance(value, int)
        return Inner
        """,
        [],
        id="class-global",
    ),
    pytest.param(
        """
        class Inner:
            nonlocal value
            value = 1
            is_integer = isinstance(value, int)
        return Inner
        """,
        ["outer"],
        id="class-nonlocal",
    ),
    pytest.param(
        """
        class Inner(select_base(isinstance(value, int))):
            value = 1
        return Inner
        """,
        ["outer"],
        id="class-base",
    ),
    pytest.param(
        """
        def inner():
            def helper(item: (value := str)):
                return item
            return isinstance(value, int)
        return inner()
        """,
        [],
        id="function-annotation-assignment-binds-in-inner",
    ),
]


@pytest.mark.parametrize(("body", "owners"), SCOPE_CASES)
def test_nested_scope_inspection_owners(body: str, owners: list[str]) -> None:
    source = "def outer(value):\n" + indent(dedent(body), "    ")
    findings = find_type_dispatches(source)
    assert [finding.function_name for finding in findings] == owners


def test_method_inspects_implicit_class_cell() -> None:
    source = """
    def outer(__class__):
        class Inner:
            def method(self):
                return isinstance(__class__, type)
        return Inner
    """
    assert find_type_dispatches(dedent(source)) == []


def test_class_body_reads_outer_class_name_before_cell_is_bound() -> None:
    source = """
    def outer(__class__):
        class Inner:
            is_class = isinstance(__class__, type)
        return Inner
    """
    [finding] = find_type_dispatches(dedent(source))
    assert finding.function_name == "outer"


@pytest.mark.parametrize(
    ("source", "owners"),
    [
        pytest.param(
            "def inspect(value): return isinstance(value, int)",
            ["inspect"],
            id="implicit-builtin",
        ),
        pytest.param(
            """
            import builtins
            import builtins as standard
            from builtins import isinstance as check_type

            def qualified(value): return builtins.isinstance(value, int)
            def module_alias(value): return standard.isinstance(value, int)
            def function_alias(value): return check_type(value, int)
            """,
            ["qualified", "module_alias", "function_alias"],
            id="explicit-imports",
        ),
        pytest.param(
            """
            def member(value, registry):
                return registry.isinstance(value, "active")

            def parameter(value, isinstance):
                return isinstance(value, "active")

            def assigned(value, registry):
                isinstance = registry.contains
                return isinstance(value, "active")
            """,
            [],
            id="unrelated-callables",
        ),
        pytest.param(
            """
            import registries as builtins
            from registry import isinstance as check_type

            def qualified(value): return builtins.isinstance(value, "active")
            def aliased(value): return check_type(value, "active")
            """,
            [],
            id="unrelated-imports",
        ),
        pytest.param(
            """
            import builtins
            from builtins import isinstance as check_type

            def module_parameter(value, builtins):
                return builtins.isinstance(value, "active")

            def module_assignment(value, registry):
                builtins = registry
                return builtins.isinstance(value, "active")

            def rebound_alias(value, registry):
                from builtins import isinstance as local_check
                local_check = registry.contains
                return local_check(value, "active")

            def alias_parameter(value, check_type):
                return check_type(value, "active")
            """,
            [],
            id="shadowed-explicit-imports",
        ),
        pytest.param(
            """
            def outer(value, registry):
                from builtins import isinstance as check_type

                def hidden(other, check_type):
                    return check_type(other, "active")

                def captured(other):
                    return check_type(other, int)

                return check_type(value, int), hidden, captured
            """,
            ["outer", "outer.captured"],
            id="nested-shadow-and-capture",
        ),
        pytest.param(
            """
            def outer(isinstance, value):
                def inner(other):
                    from builtins import isinstance
                    return isinstance(other, int)
                return isinstance(value, "active"), inner
            """,
            ["outer.inner"],
            id="nested-import-restores-builtin",
        ),
        pytest.param(
            """
            def isinstance(value, category):
                return category == "active"

            def inspect(value): return isinstance(value, "active")
            """,
            [],
            id="module-function-hides-builtin",
        ),
        pytest.param(
            "def inspect(value): return builtins.isinstance(value, int)",
            [],
            id="unbound-builtins-module",
        ),
        pytest.param(
            """
            from registry import *
            def inspect(value): return isinstance(value, "active")
            """,
            [],
            id="wildcard-import-may-hide-builtin",
        ),
        pytest.param(
            """
            import builtins

            def use_registry(registry):
                global builtins
                builtins = registry

            def inspect(value): return builtins.isinstance(value, "active")
            """,
            [],
            id="global-rebinding",
        ),
        pytest.param(
            """
            def outer(value, registry):
                from builtins import isinstance as check_type

                def use_registry():
                    nonlocal check_type
                    check_type = registry.contains

                use_registry()
                return check_type(value, "active")
            """,
            [],
            id="nonlocal-rebinding",
        ),
        pytest.param(
            """
            from builtins import isinstance as check_type

            def comprehension(value, checks):
                return [check_type(value, "active") for check_type in checks]

            def first_iterable(value):
                return [check_type for check_type in (check_type(value, int),)]
            """,
            ["first_iterable"],
            id="comprehension-binding",
        ),
        pytest.param(
            """
            def class_body(value):
                class Checks:
                    from builtins import isinstance as check_type
                    result = check_type(value, int)
                return Checks.result

            def method_body(check_type):
                class Checks:
                    from builtins import isinstance as check_type

                    def method(self, value):
                        return check_type(value, "active")
                return Checks
            """,
            ["class_body"],
            id="class-import-is-local-to-class-body",
        ),
    ],
)
def test_isinstance_call_binding(source: str, owners: list[str]) -> None:
    findings = find_type_dispatches(dedent(source))
    assert [finding.function_name for finding in findings] == owners


def test_reads_a_file(tmp_path: Path) -> None:
    source_file = tmp_path / "module.py"
    source_file.write_text(
        "def mean(values):\n    return isinstance(values, list)\n",
        encoding="utf-8",
    )
    findings = find_file_type_dispatches(str(source_file))
    assert [finding.function_name for finding in findings] == ["mean"]
