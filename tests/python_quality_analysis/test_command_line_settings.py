"""Decision table for what each CLI's argument list parses to.

Every entry point declares its arguments as a frozen dataclass that
`tyro` turns into a parser, so the thing worth pinning is the mapping
from an argument list to that dataclass. The expected values below are
written by hand rather than captured from a run: a table recording what
a reader agreed the command should accept, not a snapshot of what it
currently does.

The boundary cases matter as much as the happy ones. A variable-length
positional is satisfied by *no* arguments, so `at_least_one_path` is
what keeps `check-quality` with no files an error instead of a clean
report on nothing — the one place these parsers need a constraint that a
field type cannot state.
"""

from collections.abc import Callable

import pytest

from python_quality_analysis.analyze_call_graph import CallGraphSettings
from python_quality_analysis.analyze_call_graph import (
    parse_arguments as parse_call_graph_arguments,
)
from python_quality_analysis.check_quality import QualityCheckSettings
from python_quality_analysis.check_quality import (
    parse_arguments as parse_quality_check_arguments,
)
from python_quality_analysis.statement_counting import (
    StatementCountSettings,
)
from python_quality_analysis.statement_counting import (
    parse_arguments as parse_statement_count_arguments,
)

type ArgumentParser = Callable[[list[str]], object]

QUALITY_CHECK_CASES = {
    "one file takes every default": (
        ["a.py"],
        QualityCheckSettings(files=["a.py"]),
    ),
    "several files are all kept, in order": (
        ["a.py", "b.py", "c.py"],
        QualityCheckSettings(files=["a.py", "b.py", "c.py"]),
    ),
    "format selects json": (
        ["a.py", "--format", "json"],
        QualityCheckSettings(files=["a.py"], format="json"),
    ),
    "a language file and a budgets file are each named by path": (
        ["a.py", "--config", "rules.json", "--budgets", "budgets.json"],
        QualityCheckSettings(
            files=["a.py"], config="rules.json", budgets="budgets.json"
        ),
    ),
    "every flag at once": (
        [
            "a.py",
            "b.py",
            "--format",
            "json",
            "--project-root",
            "/proj",
            "--exclude",
            "examples/**",
            "--config",
            "rules.json",
            "--budgets",
            "budgets.json",
        ],
        QualityCheckSettings(
            files=["a.py", "b.py"],
            exclude=("examples/**",),
            format="json",
            project_root="/proj",
            config="rules.json",
            budgets="budgets.json",
        ),
    ),
}

STATEMENT_COUNT_CASES = {
    "one file takes every default": (
        ["a.py"],
        StatementCountSettings(files=["a.py"]),
    ),
    "every flag at once": (
        ["a.py", "b.py", "--config", "rules.json", "--format", "json"],
        StatementCountSettings(
            files=["a.py", "b.py"], config="rules.json", format="json"
        ),
    ),
}

CALL_GRAPH_CASES = {
    "one file takes every default": (
        ["f.py"],
        CallGraphSettings(file="f.py"),
    ),
    "an entry function narrows the graph": (
        ["f.py", "--function", "main"],
        CallGraphSettings(file="f.py", function="main"),
    ),
    "every flag at once": (
        [
            "f.py",
            "--function",
            "run",
            "--project-root",
            "/proj",
            "--format",
            "json",
            "--config",
            "rules.json",
            "--budgets",
            "budgets.json",
        ],
        CallGraphSettings(
            file="f.py",
            function="run",
            project_root="/proj",
            format="json",
            config="rules.json",
            budgets="budgets.json",
        ),
    ),
}

# Argument lists no command should accept, and the exit status argparse
# used for them — which tyro keeps, so a caller's error handling is
# unchanged.
REJECTED_ARGUMENTS: dict[str, tuple[ArgumentParser, list[str]]] = {
    "quality check without files": (parse_quality_check_arguments, []),
    "statement count without files": (parse_statement_count_arguments, []),
    "call graph without a file": (parse_call_graph_arguments, []),
    "an unknown flag": (parse_quality_check_arguments, ["a.py", "--nope"]),
    "a format outside the choices": (
        parse_quality_check_arguments,
        ["a.py", "--format", "yaml"],
    ),
    "a max depth that is not a number": (
        parse_quality_check_arguments,
        ["a.py", "--max-depth", "many"],
    ),
    # A rule threshold has one source, the language file, so no flag
    # states one: each of these is an unknown flag.
    "a statement threshold for the quality check": (
        parse_quality_check_arguments,
        ["a.py", "--statement-threshold", "12"],
    ),
    "a nesting threshold for the quality check": (
        parse_quality_check_arguments,
        ["a.py", "--nesting-threshold", "2"],
    ),
    "a nesting threshold for the call graph": (
        parse_call_graph_arguments,
        ["f.py", "--nesting-threshold", "2"],
    ),
    "a threshold for the statement count": (
        parse_statement_count_arguments,
        ["a.py", "--threshold", "20"],
    ),
}


@pytest.mark.parametrize("case", sorted(QUALITY_CHECK_CASES))
def test_quality_check_arguments_parse_as_tabled(case: str) -> None:
    arguments, expected = QUALITY_CHECK_CASES[case]
    assert parse_quality_check_arguments(arguments) == expected


@pytest.mark.parametrize("case", sorted(STATEMENT_COUNT_CASES))
def test_statement_count_arguments_parse_as_tabled(case: str) -> None:
    arguments, expected = STATEMENT_COUNT_CASES[case]
    assert parse_statement_count_arguments(arguments) == expected


@pytest.mark.parametrize("case", sorted(CALL_GRAPH_CASES))
def test_call_graph_arguments_parse_as_tabled(case: str) -> None:
    arguments, expected = CALL_GRAPH_CASES[case]
    assert parse_call_graph_arguments(arguments) == expected


@pytest.mark.parametrize("case", sorted(REJECTED_ARGUMENTS))
def test_rejected_arguments_exit_with_status_two(case: str) -> None:
    parse, arguments = REJECTED_ARGUMENTS[case]
    with pytest.raises(SystemExit) as rejection:
        parse(arguments)
    assert rejection.value.code == 2


def test_help_exits_cleanly() -> None:
    parsers: tuple[ArgumentParser, ...] = (
        parse_quality_check_arguments,
        parse_statement_count_arguments,
        parse_call_graph_arguments,
    )
    for parse in parsers:
        with pytest.raises(SystemExit) as request:
            parse(["--help"])
        assert request.value.code == 0
