"""What a budgets configuration must say, and what it may not.

The rejections are the point of this file. A configuration that quietly
loses a budget is worse than no configuration at all: the run still
produces a report, and nobody can tell which numbers made it. So every
malformed shape below is a table entry, and each names the file it came
from in the message.

The accepted shapes are checked by the loader's own doctests; here the
positive assertions only cover what a table cannot state — that the file
this release ships is the one the analyzers' defaults are read from.
"""

import json
from importlib import resources
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st
from python_source_strategies import PROPERTY_SETTINGS

from python_quality_analysis.analysis_budgets import (
    SHIPPED_BUDGETS,
    SHIPPED_FILE_NAME,
    AnalysisBudgets,
    budgets_from_argument,
    budgets_from_file,
    budgets_from_json_text,
    budgets_from_mapping,
    max_depth_from_arguments,
    shipped_budgets,
)
from python_quality_analysis.graph_traversal import DEFAULT_MAX_DEPTH

COMPLETE: dict[str, object] = {"max_depth": 6}

REJECTED_MAPPINGS: dict[str, tuple[dict[str, object], str]] = {
    "an unknown budget": (
        {**COMPLETE, "max_dpeth": 6},
        "unknown budgets: max_dpeth",
    ),
    "a rule threshold": (
        {**COMPLETE, "statement_threshold": 10},
        "unknown budgets: statement_threshold",
    ),
    "an empty configuration": ({}, "missing budgets: max_depth"),
    "a string": (
        {"max_depth": "6"},
        "max_depth must be a positive integer",
    ),
    "a float": (
        {"max_depth": 6.5},
        "max_depth must be a positive integer",
    ),
    # True is an int in Python; a budget of True would silently mean 1.
    "a boolean": (
        {"max_depth": True},
        "max_depth must be a positive integer",
    ),
    "zero": ({"max_depth": 0}, "max_depth must be a positive integer"),
    "a negative number": (
        {"max_depth": -1},
        "max_depth must be a positive integer",
    ),
    "null": ({"max_depth": None}, "max_depth must be a positive integer"),
}


@pytest.mark.parametrize("case", sorted(REJECTED_MAPPINGS))
def test_a_malformed_configuration_is_rejected(case: str) -> None:
    mapping, expected_message = REJECTED_MAPPINGS[case]
    with pytest.raises(ValueError) as rejection:
        budgets_from_mapping(mapping, "example.json")
    assert expected_message in str(rejection.value)
    assert "example.json" in str(rejection.value)


def test_a_rejected_file_is_named_in_the_error(tmp_path: Path) -> None:
    config_file = tmp_path / "budgets.json"
    config_file.write_text(json.dumps({}), encoding="utf-8")
    with pytest.raises(ValueError) as rejection:
        budgets_from_file(str(config_file))
    assert str(config_file) in str(rejection.value)


# Every one of these is a file --budgets can name, so each must fail as
# a ValueError carrying the path. A JSONDecodeError names only a line
# and column, and a TypeError out of set(values) names nothing at all;
# either one reaching the caller costs it the filename and, for the
# TypeError, exit 2.
UNUSABLE_FILE_TEXTS: dict[str, tuple[str, str]] = {
    "unparseable": ("{not json", "invalid JSON"),
    "top-level null": ("null", "expected a JSON object, got null"),
    "top-level number": ("5", "expected a JSON object, got a number"),
    "top-level list": ("[1, 2]", "expected a JSON object, got an array"),
    "top-level empty list": ("[]", "expected a JSON object, got an array"),
    "top-level string": ('"hello"', "expected a JSON object, got a string"),
    "top-level boolean": ("true", "expected a JSON object, got a boolean"),
}


@pytest.mark.parametrize("case", sorted(UNUSABLE_FILE_TEXTS))
def test_text_that_is_not_an_object_names_its_source(case: str) -> None:
    file_text, expected_message = UNUSABLE_FILE_TEXTS[case]
    with pytest.raises(ValueError) as rejection:
        budgets_from_json_text(file_text, "example.json")
    assert expected_message in str(rejection.value)
    assert "example.json" in str(rejection.value)


def test_a_missing_file_is_not_silently_ignored(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        budgets_from_file(str(tmp_path / "absent.json"))


REJECTED_ARGUMENT_FILES = {
    "incomplete": "{}",
    "a budget of zero": '{"max_depth": 0}',
    **{case: text for case, (text, _) in UNUSABLE_FILE_TEXTS.items()},
}


@pytest.mark.parametrize("case", sorted(REJECTED_ARGUMENT_FILES))
def test_a_rejected_budgets_argument_exits_with_status_two(
    case: str, tmp_path: Path
) -> None:
    # Reading the file is part of parsing the command line, so a bad
    # file is reported the way a bad flag is: status 2, not a traceback.
    config_file = tmp_path / "budgets.json"
    config_file.write_text(REJECTED_ARGUMENT_FILES[case], encoding="utf-8")
    with pytest.raises(SystemExit) as rejection:
        budgets_from_argument(str(config_file))
    assert rejection.value.code == 2


def test_an_absent_budgets_argument_exits_with_status_two(
    tmp_path: Path,
) -> None:
    with pytest.raises(SystemExit) as rejection:
        budgets_from_argument(str(tmp_path / "absent.json"))
    assert rejection.value.code == 2


def test_a_complete_configuration_round_trips(tmp_path: Path) -> None:
    config_file = tmp_path / "budgets.json"
    written = AnalysisBudgets(max_depth=4)
    config_file.write_text(json.dumps(written._asdict()), encoding="utf-8")
    assert budgets_from_file(str(config_file)) == written


def test_a_named_budgets_file_replaces_the_shipped_one(
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "budgets.json"
    config_file.write_text('{"max_depth": 2}', encoding="utf-8")
    assert max_depth_from_arguments(str(config_file), None) == 2


@pytest.mark.parametrize("budgets_named", [False, True])
def test_the_max_depth_flag_is_a_second_source_and_exits_with_status_two(
    budgets_named: bool, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Every budgets file states max_depth, the shipped one included, so
    # the flag always contradicts a file rather than filling a gap in
    # one.
    config_file = tmp_path / "budgets.json"
    config_file.write_text('{"max_depth": 2}', encoding="utf-8")
    budgets_path = str(config_file) if budgets_named else None
    with pytest.raises(SystemExit) as rejection:
        max_depth_from_arguments(budgets_path, 2)
    assert rejection.value.code == 2
    printed = capsys.readouterr().err
    assert (budgets_path or SHIPPED_FILE_NAME) in printed
    assert "--budgets" in printed


def test_the_shipped_file_travels_with_the_package() -> None:
    # Read through the package rather than from a repository path,
    # because that is how an installed copy has to find it: a file
    # outside src/python_quality_analysis would not be in the wheel at
    # all.
    shipped = resources.files("python_quality_analysis") / SHIPPED_FILE_NAME
    assert shipped.is_file()
    assert set(json.loads(shipped.read_text(encoding="utf-8"))) == set(
        AnalysisBudgets._fields
    )


def test_every_default_comes_from_the_shipped_file() -> None:
    # No budget is written in the code the analyzers are built from, so
    # each constant must equal the file.
    assert DEFAULT_MAX_DEPTH == SHIPPED_BUDGETS.max_depth
    assert SHIPPED_BUDGETS == shipped_budgets()


# --- The general rule, not just the shapes above ----------------------
#
# The table names shapes a human chose; these state the law that makes
# those shapes rejections in the first place. --budgets accepts
# arbitrary bytes from a user, so the domain is unbounded and a table
# cannot close it (SMELL-H13).

JSON_VALUES_THAT_ARE_NOT_OBJECTS = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(),
    st.floats(allow_nan=False, allow_infinity=False),
    st.text(),
    st.lists(st.integers()),
)

ARBITRARY_TEXT = st.text(max_size=40)


@PROPERTY_SETTINGS
@given(value=JSON_VALUES_THAT_ARE_NOT_OBJECTS)
def test_json_that_is_not_an_object_is_always_rejected(value: object) -> None:
    with pytest.raises(ValueError) as rejection:
        budgets_from_json_text(json.dumps(value), "example.json")
    assert "example.json" in str(rejection.value)


@PROPERTY_SETTINGS
@given(file_text=ARBITRARY_TEXT)
def test_any_text_fails_only_as_a_value_error_naming_its_source(
    file_text: str,
) -> None:
    # A top-level `null` reaching set(values) would raise TypeError,
    # which budgets_from_argument does not catch, so main would exit 1
    # -- the status callers read as "violations found". Any exception
    # other than ValueError propagates and fails this test.
    try:
        budgets_from_json_text(file_text, "example.json")
    except ValueError as rejection:
        assert "example.json" in str(rejection)


def test_a_rejected_budgets_argument_prints_one_line_naming_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config_file = tmp_path / "budgets.json"
    config_file.write_text("null", encoding="utf-8")
    with pytest.raises(SystemExit):
        budgets_from_argument(str(config_file))
    printed = capsys.readouterr().err.splitlines()
    assert len(printed) == 1
    assert printed[0].startswith("error: ")
    assert str(config_file) in printed[0]
