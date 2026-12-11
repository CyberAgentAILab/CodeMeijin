"""Calibration table: what each SMELL-C1 fixture asks a reader to hold.

``examples/quality-analysis/smell_c1_oversized_function/`` teaches the
rule by example, so a fixture is only worth reading while its number is
the number the rule gives. ``test_example_fixtures.py`` pins the verdict
— which smell each file reports — and a verdict survives a drifted
fixture: a function recalibrated from eleven statements to nineteen
still reports SMELL-C1, and still tells the reader something false about
where the limit is.

Each row below names one function of the corpus, the count a reader
arrives at by applying the rule in ``spec/statement_count.py``, and the
derivation that produces it. Every number was worked out by reading the
rule and adding up its clauses, not by running the counter over the
file, so a row that disagrees with the code is a finding about the
fixture or the counter rather than a number to be edited.

The rule, in the three sentences the rows apply:

1. One addend is one step -- one statement the reader walks -- and a
   compound statement is one addend of its own plus everything its
   clauses hold.
2. Prose -- a plain string literal and nothing else -- costs nothing,
   wherever it sits, because prose is a constant.
3. A nested definition costs one, whatever its body does.
"""

import ast
from pathlib import Path
from typing import NamedTuple

import pytest

from python_quality_analysis.rule_thresholds import SHIPPED_RULE_THRESHOLDS
from python_quality_analysis.statement_counting import (
    count_function_statements,
)
from spec.statement_count import count_of_function

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIRECTORY = (
    REPO_ROOT / "examples" / "quality-analysis" / "smell_c1_oversized_function"
)
THRESHOLD = SHIPPED_RULE_THRESHOLDS.statement_limit
# A violation fixture teaches where the limit is only while it sits near
# it: two steps over is unmistakably over, and moves if the limit moves.
MAXIMUM_OVERSHOOT = 2


class CalibrationRow(NamedTuple):
    """One corpus function, its hand-derived count, and how that count
    was got.

    Attributes:
        fixture: File name inside the SMELL-C1 corpus directory.
        function: Name of the definition the row measures.
        expected: The count derived by hand from the rule.
        derivation: The addends, each labelled with the clause behind
        it.
    """

    fixture: str
    function: str
    expected: int
    derivation: str


CALIBRATION_TABLE: tuple[CalibrationRow, ...] = (
    # --- A flat sequence spends one step per binding ------------------
    CalibrationRow(
        "violation_sequential_statements.py",
        "build_sales_report",
        12,
        "11 (assignments; the wrapped list literal is one) + 1 (return) = 12",
    ),
    CalibrationRow(
        "compliant_sequential_statements.py",
        "compute_sales_metrics",
        2,
        "1 (total) + 1 (return) = 2",
    ),
    CalibrationRow(
        "compliant_sequential_statements.py",
        "format_metric_lines",
        1,
        "1 (return of a list literal; an expression holds no statements) = 1",
    ),
    CalibrationRow(
        "compliant_sequential_statements.py",
        "build_sales_report",
        6,
        "5 (metrics, metric_lines, header, separator, footer)"
        " + 1 (return) = 6",
    ),
    # --- A sibling guard is two steps, a table is one -----------------
    CalibrationRow(
        "violation_multi_branch.py",
        "describe_http_status",
        11,
        "5 (sibling ifs) + 5 (their returns) + 1 (fallback return) = 11",
    ),
    CalibrationRow(
        "compliant_multi_branch.py",
        "describe_http_status",
        1,
        "1 (return of a dict lookup; the table is data, not control flow) = 1",
    ),
    # --- A method is measured like any other function -----------------
    CalibrationRow(
        "violation_class_method.py",
        "__init__",
        1,
        "1 (the member assignment) = 1",
    ),
    CalibrationRow(
        "violation_class_method.py",
        "render",
        12,
        "11 (assignments; each comprehension is one) + 1 (return) = 12",
    ),
    CalibrationRow(
        "compliant_class_method.py",
        "format_item_lines",
        1,
        "1 (return of a comprehension) = 1",
    ),
    CalibrationRow(
        "compliant_class_method.py",
        "compute_invoice_totals",
        3,
        "1 (subtotal) + 1 (tax) + 1 (return) = 3",
    ),
    CalibrationRow(
        "compliant_class_method.py",
        "format_total_lines",
        1,
        "1 (return of a list literal) = 1",
    ),
    CalibrationRow(
        "compliant_class_method.py",
        "__init__",
        1,
        "1 (the member assignment) = 1",
    ),
    CalibrationRow(
        "compliant_class_method.py",
        "render",
        5,
        "4 (header, item_lines, totals, total_lines) + 1 (return) = 5",
    ),
    # --- Wrapping is not a step ---------------------------------------
    CalibrationRow(
        "violation_wrapped_call.py",
        "compose_delivery_notice",
        12,
        "11 (assignments) + 1 (return) = 12",
    ),
    CalibrationRow(
        "compliant_wrapped_call.py",
        "compose_delivery_notice",
        8,
        "7 (assignments; a call split over several lines is one) "
        "+ 1 (return) = 8",
    ),
    # --- A case header opens a clause, not a step ---------------------
    CalibrationRow(
        "violation_match_dispatch.py",
        "describe_signal",
        12,
        "1 (match) + 11 (case bodies, one return each) = 12",
    ),
    CalibrationRow(
        "compliant_match_dispatch.py",
        "describe_signal",
        5,
        "1 (match) + 4 (case bodies; an alternation pattern is one case) = 5",
    ),
    # --- An elif is an if inside an else ------------------------------
    CalibrationRow(
        "violation_elif_branch.py",
        "format_alert",
        11,
        "1 (if) + 1 (its body) + 1 (the elif, a nested if) + 1 (its body) "
        "+ 1 (else body) + 5 (assignments) + 1 (return) = 11",
    ),
    CalibrationRow(
        "compliant_elif_branch.py",
        "prefix_for_level",
        1,
        "1 (return of a dict lookup) = 1",
    ),
    CalibrationRow(
        "compliant_elif_branch.py",
        "box_in_rule",
        3,
        "2 (boxed, border) + 1 (return) = 3",
    ),
    CalibrationRow(
        "compliant_elif_branch.py",
        "format_alert",
        3,
        "2 (prefix, stamped) + 1 (return) = 3",
    ),
    # --- A nested definition costs one, and is measured on its own ----
    CalibrationRow(
        "violation_nested_definition.py",
        "build_shipping_label",
        3,
        "1 (the nested def, whatever its body holds) + 1 (address) "
        "+ 1 (return) = 3",
    ),
    CalibrationRow(
        "violation_nested_definition.py",
        "format_address",
        11,
        "10 (assignments) + 1 (return) = 11",
    ),
    CalibrationRow(
        "compliant_nested_definition.py",
        "format_address_lines",
        3,
        "2 (locality, lines) + 1 (return) = 3",
    ),
    CalibrationRow(
        "compliant_nested_definition.py",
        "rule_off",
        2,
        "1 (ruled) + 1 (return) = 2",
    ),
    CalibrationRow(
        "compliant_nested_definition.py",
        "build_shipping_label",
        3,
        "2 (lines, address; a call costs one step, as the def did) "
        "+ 1 (return) = 3",
    ),
)

ROW_IDENTIFIERS: list[str] = [
    f"{row.fixture}::{row.function}" for row in CALIBRATION_TABLE
]

CORPUS_FIXTURES = sorted(CORPUS_DIRECTORY.glob("*.py"))


def definitions_in(
    fixture: Path,
) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Return every definition a fixture holds, nested ones included."""
    tree = ast.parse(fixture.read_text(encoding="utf-8"))
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    ]


def definition_named(
    row: CalibrationRow,
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """Return the definition one row measures."""
    fixture = CORPUS_DIRECTORY / row.fixture
    matches = [
        node for node in definitions_in(fixture) if node.name == row.function
    ]
    if len(matches) != 1:
        raise LookupError(
            f"{row.fixture} defines {len(matches)} {row.function}"
        )
    return matches[0]


def disagreement_message(row: CalibrationRow, counted: int) -> str:
    """Return the message a row prints when the count is not the derived
    one."""
    return (
        f"{row.fixture}::{row.function}: counted {counted}, but the rule "
        f"gives {row.expected} as {row.derivation}"
    )


def body_line_span(definition: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Return how many physical lines a definition's body occupies."""
    last_line = definition.body[-1].end_lineno
    if last_line is None:
        raise ValueError(f"{definition.name} has an unpositioned body")
    return last_line - definition.body[0].lineno + 1


@pytest.mark.parametrize("row", CALIBRATION_TABLE, ids=ROW_IDENTIFIERS)
def test_implementation_reports_the_hand_derived_count(
    row: CalibrationRow,
) -> None:
    counted = count_function_statements(definition_named(row))
    assert counted == row.expected, disagreement_message(row, counted)


@pytest.mark.parametrize("row", CALIBRATION_TABLE, ids=ROW_IDENTIFIERS)
def test_reference_model_reports_the_hand_derived_count(
    row: CalibrationRow,
) -> None:
    counted = count_of_function(definition_named(row))
    assert counted == row.expected, disagreement_message(row, counted)


def test_table_covers_every_definition_in_the_corpus() -> None:
    tabled = {(row.fixture, row.function) for row in CALIBRATION_TABLE}
    present = {
        (fixture.name, definition.name)
        for fixture in CORPUS_FIXTURES
        for definition in definitions_in(fixture)
    }
    assert tabled == present


OVER_THRESHOLD_ROWS: tuple[CalibrationRow, ...] = tuple(
    row for row in CALIBRATION_TABLE if row.expected > THRESHOLD
)


def test_only_violation_fixtures_hold_a_function_over_the_threshold() -> None:
    over = {row.fixture for row in OVER_THRESHOLD_ROWS}
    expected = {
        fixture.name
        for fixture in CORPUS_FIXTURES
        if fixture.name.startswith("violation_")
    }
    assert over == expected


@pytest.mark.parametrize(
    "row",
    OVER_THRESHOLD_ROWS,
    ids=[f"{row.fixture}::{row.function}" for row in OVER_THRESHOLD_ROWS],
)
def test_violating_functions_sit_close_to_the_threshold(
    row: CalibrationRow,
) -> None:
    """A violation calibrated far above the limit stops testing the
    limit.

    A fixture at nineteen statements reports SMELL-C1 under a threshold
    of ten and under one of fifteen, so it pins neither. Every violating
    function here is close enough that moving the limit moves the
    verdict.
    """
    assert row.expected <= THRESHOLD + MAXIMUM_OVERSHOOT, disagreement_message(
        row, row.expected
    )


def test_wrapping_costs_lines_and_not_steps() -> None:
    """Layout moves the line span and leaves the count alone.

    ``compliant_wrapped_call`` is the longer file of its pair on the
    page and the smaller one in the count, which is only possible
    because the wrapping a formatter chose is absent from the rule
    rather than exempted by it.
    """
    violation = definition_named(
        CalibrationRow(
            "violation_wrapped_call.py", "compose_delivery_notice", 12, ""
        )
    )
    compliant = definition_named(
        CalibrationRow(
            "compliant_wrapped_call.py", "compose_delivery_notice", 8, ""
        )
    )
    assert body_line_span(compliant) > body_line_span(violation)
    assert count_function_statements(compliant) < count_function_statements(
        violation
    )
