"""Tests for conditional_guard_analysis.py (SMELL-H10).

find_guard_expression_occurrences reports the flat guard-as-expression
forms: validation fallback ternaries, single-variable if/elif/else
assignment chains, and stacked ternaries. The endorsed value-mapping
ternary (``'A' if score > 80 else 'B'``) must never be reported.
"""

import ast

from python_quality_analysis.conditional_guard_analysis import (
    ASSIGNMENT_CHAIN_DETAIL,
    STACKED_TERNARY_DETAIL,
    VALIDATION_FALLBACK_DETAIL,
    GuardExpressionOccurrence,
    find_guard_expression_occurrences,
)
from python_quality_analysis.function_analysis import functions_from_source


def _occurrences(source: str) -> list[GuardExpressionOccurrence]:
    """Run the detector on the first definition in the source."""
    return find_guard_expression_occurrences(ast.parse(source).body[0])


class TestValidationFallbackTernary:
    def test_isinstance_guard_in_return(self) -> None:
        source = (
            "def edited_path(tool_input):\n"
            "    return tool_input.get('p')"
            " if isinstance(tool_input, dict) else ''\n"
        )
        assert _occurrences(source) == [
            GuardExpressionOccurrence(2, VALIDATION_FALLBACK_DETAIL)
        ]

    def test_isinstance_guard_in_assignment(self) -> None:
        source = (
            "def edited_path(tool_input):\n"
            "    path = tool_input.get('p')"
            " if isinstance(tool_input, dict) else ''\n"
            "    return path.strip()\n"
        )
        assert [occurrence.line for occurrence in _occurrences(source)] == [2]

    def test_negated_isinstance_with_default_first(self) -> None:
        source = (
            "def edited_path(path):\n"
            "    return '' if not isinstance(path, str) else path\n"
        )
        assert _occurrences(source) == [
            GuardExpressionOccurrence(2, VALIDATION_FALLBACK_DETAIL)
        ]

    def test_is_not_none_guard(self) -> None:
        source = (
            "def label(user):\n"
            "    return user.name if user is not None else ''\n"
        )
        assert len(_occurrences(source)) == 1

    def test_truthiness_of_the_value_expression_itself(self) -> None:
        source = "def label(name):\n    return name if name else 'anonymous'\n"
        assert len(_occurrences(source)) == 1

    def test_all_caps_name_counts_as_default(self) -> None:
        source = (
            "def timeout(value):\n"
            "    return value if value is not None else DEFAULT_TIMEOUT\n"
        )
        assert len(_occurrences(source)) == 1

    def test_empty_literal_counts_as_default(self) -> None:
        source = (
            "def items(data):\n"
            "    return data if isinstance(data, list) else []\n"
        )
        assert len(_occurrences(source)) == 1

    def test_value_mapping_ternary_is_endorsed(self) -> None:
        source = "def grade(score):\n    return 'A' if score > 80 else 'B'\n"
        assert _occurrences(source) == []

    def test_guard_test_mapping_both_outcomes_to_constants_is_selection(
        self,
    ) -> None:
        source = (
            "def presence(value):\n"
            "    return 'missing' if value is None else 'present'\n"
        )
        assert _occurrences(source) == []

    def test_guard_test_with_two_computed_branches_is_selection(self) -> None:
        source = (
            "def pick(value, primary, fallback):\n"
            "    return primary if value is None else fallback\n"
        )
        assert _occurrences(source) == []

    def test_non_guard_test_with_default_branch_is_not_reported(self) -> None:
        source = "def suffix(count):\n    return '' if count == 1 else 's'\n"
        assert _occurrences(source) == []


class TestAssignmentChain:
    def test_if_elif_else_chain_returned_right_after(self) -> None:
        source = (
            "def label(x):\n"
            "    if x < 0:\n"
            "        value = 'negative'\n"
            "    elif x == 0:\n"
            "        value = 'zero'\n"
            "    else:\n"
            "        value = 'positive'\n"
            "    return value\n"
        )
        assert _occurrences(source) == [
            GuardExpressionOccurrence(2, ASSIGNMENT_CHAIN_DETAIL)
        ]

    def test_plain_if_else_is_also_a_chain(self) -> None:
        source = (
            "def label(x):\n"
            "    if x < 0:\n"
            "        value = 'negative'\n"
            "    else:\n"
            "        value = 'positive'\n"
            "    return value\n"
        )
        assert len(_occurrences(source)) == 1

    def test_chain_without_terminal_else_is_not_reported(self) -> None:
        source = (
            "def label(x, config):\n"
            "    if x < 0:\n"
            "        config = negate(config)\n"
            "    return config\n"
        )
        assert _occurrences(source) == []

    def test_chain_not_followed_by_return_is_not_reported(self) -> None:
        source = (
            "def label(x):\n"
            "    if x < 0:\n"
            "        value = 'negative'\n"
            "    else:\n"
            "        value = 'positive'\n"
            "    print(value)\n"
        )
        assert _occurrences(source) == []

    def test_return_of_a_different_variable_is_not_reported(self) -> None:
        source = (
            "def label(x, other):\n"
            "    if x < 0:\n"
            "        value = 'negative'\n"
            "    else:\n"
            "        value = 'positive'\n"
            "    return other\n"
        )
        assert _occurrences(source) == []

    def test_branch_with_extra_statement_is_not_reported(self) -> None:
        source = (
            "def label(x):\n"
            "    if x < 0:\n"
            "        log(x)\n"
            "        value = 'negative'\n"
            "    else:\n"
            "        value = 'positive'\n"
            "    return value\n"
        )
        assert _occurrences(source) == []

    def test_branches_assigning_different_variables_are_not_reported(
        self,
    ) -> None:
        source = (
            "def label(x):\n"
            "    if x < 0:\n"
            "        value = 'negative'\n"
            "    else:\n"
            "        other = 'positive'\n"
            "    return value\n"
        )
        assert _occurrences(source) == []

    def test_chain_inside_a_compound_statement_is_found(self) -> None:
        source = (
            "def label(items):\n"
            "    for item in items:\n"
            "        if item < 0:\n"
            "            value = 'negative'\n"
            "        else:\n"
            "            value = 'positive'\n"
            "        return value\n"
        )
        assert [occurrence.line for occurrence in _occurrences(source)] == [3]


class TestStackedTernary:
    def test_ternary_in_the_else_branch(self) -> None:
        source = (
            "def level(p):\n"
            "    return 'empty' if p == 0"
            " else ('low' if p < 20 else 'charged')\n"
        )
        assert _occurrences(source) == [
            GuardExpressionOccurrence(2, STACKED_TERNARY_DETAIL)
        ]

    def test_ternary_in_the_body_branch(self) -> None:
        source = (
            "def level(p):\n"
            "    return ('low' if p < 20 else 'charged')"
            " if p > 0 else 'empty'\n"
        )
        assert len(_occurrences(source)) == 1

    def test_ternary_nested_inside_a_call_in_a_branch(self) -> None:
        source = (
            "def level(p, q):\n"
            "    return clamp('low' if q else 'high') if p else 'empty'\n"
        )
        assert _occurrences(source) == [
            GuardExpressionOccurrence(2, STACKED_TERNARY_DETAIL)
        ]


class TestScopeAndOrdering:
    def test_non_function_node_returns_empty(self) -> None:
        assert (
            find_guard_expression_occurrences(ast.parse("x = 1").body[0]) == []
        )

    def test_clean_function_returns_empty(self) -> None:
        source = (
            "def extract(event):\n"
            "    payload = event.get('payload', {})\n"
            "    if not isinstance(payload, dict):\n"
            "        return ''\n"
            "    return payload.get('path', '')\n"
        )
        assert _occurrences(source) == []

    def test_nested_function_occurrences_belong_to_the_nested_function(
        self,
    ) -> None:
        source = (
            "def outer(name):\n"
            "    def inner(value):\n"
            "        return value if value else ''\n"
            "    return inner(name)\n"
        )
        assert _occurrences(source) == []
        functions = functions_from_source(source)
        assert len(functions["outer.inner"].guard_expression_occurrences) == 1

    def test_occurrences_are_sorted_by_line(self) -> None:
        # The ternary (line 3) is collected before the chain (line 2),
        # so this pins the sort; the ternary sits inside a branch of the
        # chain itself.
        source = (
            "def messy(x, name):\n"
            "    if x < 0:\n"
            "        value = name if name else 'anonymous'\n"
            "    else:\n"
            "        value = 'positive'\n"
            "    return value\n"
        )
        assert [occurrence.line for occurrence in _occurrences(source)] == [
            2,
            3,
        ]


class TestFunctionAnalysisIntegration:
    def test_occurrences_are_attached_to_function_info(self) -> None:
        source = "def grade(name):\n    return name if name else 'anonymous'\n"
        info = functions_from_source(source)["grade"]
        assert info.guard_expression_occurrences == (
            GuardExpressionOccurrence(2, VALIDATION_FALLBACK_DETAIL),
        )
