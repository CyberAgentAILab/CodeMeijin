"""Tests for function_analysis.py.

These tests define the expected specification for the parsing layer used
by call-graph analysis: delegation detection, call extraction, function
collection (qualified names), and call-name resolution.

All tests use inline source strings and no file I/O (per #208). The
public entry point `parse_file_functions` reads from disk, so its
parsing behavior is exercised through `functions_from_source`, which
shares all of its parsing with it and takes the source as a string.
"""

import ast
import textwrap

import pytest
from hypothesis import given
from hypothesis import strategies as st
from python_source_strategies import PROPERTY_SETTINGS

from python_quality_analysis.function_analysis import (
    FunctionInfo,
    _resolve_call_name,
    count_parameters,
    detect_pure_delegator,
    extract_calls,
    functions_from_source,
)


def _func(source: str) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """Return the first function definition node in source."""
    function = ast.parse(textwrap.dedent(source)).body[0]
    assert isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
    return function


def _call_func(expression: str) -> ast.expr:
    """Return the `func` node of a call expression (e.g. `a.b.c` from
    `a.b.c()`)."""
    call = ast.parse(expression, mode="eval").body
    assert isinstance(call, ast.Call)
    return call.func


def _attribute_chain(root: ast.expr, attributes: list[str]) -> ast.expr:
    """Return `root.a.b...` for the given attribute names, as AST
    nodes."""
    target = root
    for attribute in attributes:
        target = ast.Attribute(value=target, attr=attribute, ctx=ast.Load())
    return target


IDENTIFIERS = st.from_regex(r"[a-z_][a-z0-9_]{0,5}", fullmatch=True)

# Receivers that no name binds: a call result, an operator result, a
# subscript, a literal, and super().
COMPUTED_RECEIVERS = ("f()", "(a / b)", "x[0]", "''", "super()")

COMPUTED_RECEIVER_CALLS = (
    "f().g()",
    "(a / b).g()",
    "x[0].g()",
    "''.join()",
    "super().g()",
)


def _functions(source: str) -> dict[str, FunctionInfo]:
    """Collect functions from inline source without file I/O (mirrors
    parse_file_functions)."""
    return functions_from_source(textwrap.dedent(source), "<test>")


# ----------------------------------------------------------------------
# detect_pure_delegator
# ----------------------------------------------------------------------


class TestDetectPureDelegator:
    def test_return_simple_call_is_pure(self) -> None:
        assert detect_pure_delegator(_func("def a():\n    return f()")) is True

    def test_return_call_with_nested_call_arg_is_not_pure(self) -> None:
        assert (
            detect_pure_delegator(_func("def a():\n    return f(g())"))
            is False
        )

    def test_docstring_then_return_call_is_pure(self) -> None:
        source = 'def a():\n    """doc"""\n    return f()'
        assert detect_pure_delegator(_func(source)) is True

    def test_two_statements_is_not_pure(self) -> None:
        source = "def a():\n    x = 1\n    return f()"
        assert detect_pure_delegator(_func(source)) is False

    def test_bare_call_expression_is_pure(self) -> None:
        assert detect_pure_delegator(_func("def a():\n    f()")) is True

    def test_return_non_call_is_not_pure(self) -> None:
        assert (
            detect_pure_delegator(_func("def a():\n    return x + 1")) is False
        )

    def test_nested_call_in_keyword_arg_is_not_pure(self) -> None:
        assert (
            detect_pure_delegator(_func("def a():\n    return f(key=g())"))
            is False
        )

    def test_simple_args_and_kwargs_is_pure(self) -> None:
        assert (
            detect_pure_delegator(_func("def a():\n    return f(1, key=2)"))
            is True
        )

    def test_bare_return_without_value_is_not_pure(self) -> None:
        assert detect_pure_delegator(_func("def a():\n    return")) is False

    def test_pass_body_is_not_pure(self) -> None:
        assert detect_pure_delegator(_func("def a():\n    pass")) is False


# ----------------------------------------------------------------------
# extract_calls
# ----------------------------------------------------------------------


class TestExtractCalls:
    def test_simple_call(self) -> None:
        assert extract_calls(_func("def a():\n    f()")) == ["f"]

    def test_attribute_call(self) -> None:
        assert extract_calls(_func("def a():\n    obj.method()")) == [
            "obj.method"
        ]

    def test_nested_calls_capture_both(self) -> None:
        assert set(extract_calls(_func("def a():\n    f(g())"))) == {"f", "g"}

    def test_calls_inside_conditionals(self) -> None:
        source = "def a():\n    if x:\n        f()\n    else:\n        g()"
        assert set(extract_calls(_func(source))) == {"f", "g"}

    def test_no_calls_returns_empty_list(self) -> None:
        assert extract_calls(_func("def a():\n    x = 1")) == []


# ----------------------------------------------------------------------
# parse_file_functions (via functions_from_source; inline source, no
# file I/O)
# ----------------------------------------------------------------------


class TestParseFileFunctions:
    def test_top_level_functions(self) -> None:
        functions = _functions("def a():\n    pass\ndef b():\n    pass")
        assert set(functions) == {"a", "b"}

    def test_class_method_uses_qualified_name(self) -> None:
        functions = _functions(
            "class C:\n    def m(self) -> None:\n        pass"
        )
        assert "C.m" in functions
        assert functions["C.m"].name == "m"
        assert functions["C.m"].qualified_name == "C.m"

    def test_nested_function_uses_dotted_name(self) -> None:
        functions = _functions("def outer():\n    def inner():\n        pass")
        assert set(functions) == {"outer", "outer.inner"}

    def test_async_function_is_collected(self) -> None:
        functions = _functions("async def a():\n    pass")
        assert "a" in functions

    def test_def_inside_conditional_is_collected(self) -> None:
        functions = _functions("if flag:\n    def a():\n        pass")
        assert "a" in functions

    def test_def_inside_loop_and_try_is_collected(self) -> None:
        source = (
            "for item in items:\n"
            "    def in_loop():\n"
            "        pass\n"
            "try:\n"
            "    def in_try():\n"
            "        pass\n"
            "except ValueError:\n"
            "    pass"
        )
        functions = _functions(source)
        assert {"in_loop", "in_try"} <= set(functions)

    def test_def_guarded_inside_function_keeps_enclosing_prefix(self) -> None:
        source = (
            "def outer():\n    if flag:\n        def inner():\n"
            "            pass"
        )
        functions = _functions(source)
        assert set(functions) == {"outer", "outer.inner"}

    def test_decorated_function_is_collected(self) -> None:
        functions = _functions("@deco\ndef a():\n    pass")
        assert "a" in functions

    def test_function_info_fields_populated(self) -> None:
        info = _functions("def a():\n    return f()")["a"]
        assert info.name == "a"
        assert info.file_path == "<test>"
        assert info.is_pure_delegator is True
        assert info.calls == ("f",)

    def test_parameter_count_is_populated(self) -> None:
        info = _functions("def a(x, y, z):\n    pass")["a"]
        assert info.parameter_count == 3


# ----------------------------------------------------------------------
# count_parameters (SMELL-H1 counting policy)
# ----------------------------------------------------------------------


class TestCountParameters:
    def test_no_parameters(self) -> None:
        assert count_parameters(_func("def f():\n    pass")) == 0

    def test_regular_parameters_count_one_each(self) -> None:
        assert count_parameters(_func("def f(a, b, c):\n    pass")) == 3

    def test_positional_only_and_keyword_only_are_counted(self) -> None:
        assert (
            count_parameters(_func("def f(a, b, /, c, *, d):\n    pass")) == 4
        )

    def test_var_args_and_kwargs_count_one_each(self) -> None:
        assert (
            count_parameters(_func("def f(a, *args, **kwargs):\n    pass"))
            == 3
        )

    def test_leading_self_is_excluded(self) -> None:
        assert count_parameters(_func("def m(self, a, b):\n    pass")) == 2

    def test_leading_cls_is_excluded(self) -> None:
        assert count_parameters(_func("def m(cls, a):\n    pass")) == 1

    def test_self_in_later_position_is_counted(self) -> None:
        # Only a *leading* receiver is implicit; anything else is
        # caller-supplied.
        assert count_parameters(_func("def f(a, self):\n    pass")) == 2

    def test_defaults_do_not_reduce_the_count(self) -> None:
        # Callers still face the full signature even when defaults
        # exist.
        assert count_parameters(_func("def f(a, b=1, c=2):\n    pass")) == 3

    def test_async_function_is_counted(self) -> None:
        assert count_parameters(_func("async def f(a, b):\n    pass")) == 2


# ----------------------------------------------------------------------
# _resolve_call_name
# ----------------------------------------------------------------------


class TestResolveCallName:
    def test_plain_name(self) -> None:
        assert _resolve_call_name(_call_func("f()")) == "f"

    def test_attribute_access(self) -> None:
        assert _resolve_call_name(_call_func("obj.method()")) == "obj.method"

    def test_chained_attributes(self) -> None:
        assert _resolve_call_name(_call_func("a.b.c()")) == "a.b.c"

    def test_unresolvable_subscript_returns_none(self) -> None:
        assert _resolve_call_name(_call_func("arr[0]()")) is None

    @pytest.mark.parametrize("expression", COMPUTED_RECEIVER_CALLS)
    def test_attribute_on_computed_receiver_returns_none(
        self, expression: str
    ) -> None:
        # A bare "g" would match a module function named g (#700).
        assert _resolve_call_name(_call_func(expression)) is None

    @PROPERTY_SETTINGS
    @given(
        root_name=IDENTIFIERS,
        attributes=st.lists(IDENTIFIERS, max_size=4),
    )
    def test_chain_on_a_plain_name_resolves_to_its_dotted_path(
        self, root_name: str, attributes: list[str]
    ) -> None:
        root = ast.Name(id=root_name, ctx=ast.Load())
        target = _attribute_chain(root, attributes)
        expected_name = ".".join([root_name, *attributes])
        assert _resolve_call_name(target) == expected_name

    @PROPERTY_SETTINGS
    @given(
        receiver_source=st.sampled_from(COMPUTED_RECEIVERS),
        attributes=st.lists(IDENTIFIERS, max_size=4),
    )
    def test_chain_on_a_computed_receiver_is_unresolvable(
        self, receiver_source: str, attributes: list[str]
    ) -> None:
        root = ast.parse(receiver_source, mode="eval").body
        target = _attribute_chain(root, attributes)
        assert _resolve_call_name(target) is None
