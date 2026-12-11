"""No hand-written page under ``docs/`` writes out a threshold the
registry owns.

A language file in ``rules/`` holds each number a rule enforces, such as
how many statements a function body may hold. A page that writes the
number out is right on the day it is written and wrong on the day the
registry changes it, and nothing reports it. A page names the rule
instead, and links to the rule's page in ``docs/smells/``, which is
generated from the registry and states the number.

A generated page states the numbers on purpose, so it is skipped, and so
is a fenced code block, which shows what a program holds. Any other
match must be recorded below with its reason and how many times it
occurs. The count must hold exactly, so the allowlist cannot grow stale
and one entry cannot cover a new copy.

The second half of the file runs the scan on input of its own. A scan
that matches nothing would pass every check above while checking none.
"""

from collections import Counter
from pathlib import Path
from typing import NamedTuple

import pytest
from raw_registry_documents import (
    member_object,
    registry_document,
    smell_entries,
)
from threshold_copy_scan import (
    Limit,
    ThresholdQuote,
    limit_unit,
    prose_blocks,
    threshold_quotes,
    unit_nouns,
)

from rule_documents.document_assembly import GENERATED_NOTICE
from spec.validation_case_reader import JsonObject

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
GENERAL_LAYER_FILE = "quality_rules.json"
LANGUAGE_FILES = sorted(
    path.name
    for path in (REPOSITORY_ROOT / "rules").glob("*.json")
    if path.name != GENERAL_LAYER_FILE
)
DOCUMENTS = sorted(
    path.relative_to(REPOSITORY_ROOT).as_posix()
    for path in (REPOSITORY_ROOT / "docs").rglob("*.md")
)


class AllowedQuote(NamedTuple):
    """How often a quote that is not a copy occurs, and why it is
    not one."""

    occurrences: int
    reason: str


# Keyed by file and the quote, as written.
ALLOWED_QUOTES = {
    ("docs/principles/module_organization.md", "3 levels"): AllowedQuote(
        2,
        "The depth of nested call expressions such as f(g(h(x))), which"
        " no smell measures. The 3 is not SMELL-H2's nesting limit.",
    ),
}


def read(path: str) -> str:
    """Return the text of one file of the repository."""
    return (REPOSITORY_ROOT / path).read_text(encoding="utf-8")


def rule_sentences() -> dict[str, str]:
    """Return the rule sentence of every active smell, by ID."""
    return {
        smell_id: str(entry["rule"])
        for smell_id, entry in smell_entries().items()
        if entry["status"] == "active"
    }


def language_parameters() -> list[tuple[str, JsonObject]]:
    """Return the parameter values of each smell, once per language
    file that sets them."""
    return [
        (smell_id, member_object(values, smell_id, file_name))
        for file_name in LANGUAGE_FILES
        for values in [
            member_object(
                registry_document(file_name), "parameters", file_name
            )
        ]
        for smell_id in values
    ]


def registry_limits() -> list[Limit]:
    """Return every threshold the language files hold, each with the
    nouns that name what it counts."""
    sentences = rule_sentences()
    return sorted(
        {
            Limit(int(str(value)), unit_nouns(limit_unit(sentence, name)))
            for smell_id, values in language_parameters()
            for sentence in [sentences[smell_id]]
            for name, value in values.items()
        }
    )


def hand_written_documents() -> list[str]:
    """Return every page under ``docs/`` the generator did not write."""
    return [path for path in DOCUMENTS if GENERATED_NOTICE not in read(path)]


def quote_keys() -> Counter[tuple[str, str]]:
    """Return the file and text of every threshold quote, with how many
    times each one occurs."""
    limits = registry_limits()
    return Counter(
        (path, quote.excerpt)
        for path in hand_written_documents()
        for quote in threshold_quotes(prose_blocks(read(path)), limits)
    )


def test_no_hand_written_page_writes_out_a_threshold() -> None:
    found = quote_keys()
    unexplained = sorted(set(found) - set(ALLOWED_QUOTES))
    assert unexplained == [], (
        "Name the rule and link to its page in docs/smells/ instead"
        " of writing its number"
    )
    allowed = {key: found[key] for key in ALLOWED_QUOTES}
    assert allowed == {
        key: quote.occurrences for key, quote in ALLOWED_QUOTES.items()
    }


def test_every_language_file_contributes_a_limit() -> None:
    """Fail when the scan reads no threshold, which would let every page
    pass."""
    assert LANGUAGE_FILES
    assert registry_limits()


# Each row is one shape of prose, and whether the scan must report it.
# The oracle is the rule: a limit's value written before the noun it
# counts is a copy, and the same number counting something else is not.
STATEMENT_LIMIT = Limit(10, unit_nouns("statements"))
PARAMETER_LIMIT = Limit(5, unit_nouns("parameters"))
PROSE_SHAPES = [
    pytest.param("Keep it ≤10 statements.", True, id="at-most"),
    pytest.param("more than 10 statements", True, id="more-than"),
    pytest.param("hold ≤10 steps in the body", True, id="synonym"),
    pytest.param("≤10-statement functions", True, id="hyphenated"),
    pytest.param("10+ statements", True, id="plus"),
    pytest.param("10 or more statements", True, id="or-more"),
    pytest.param("≤10 **statements**", True, id="bold-unit"),
    pytest.param("**10** statements", True, id="bold-value"),
    pytest.param("10 [statements](a.md)", True, id="link"),
    pytest.param("10 `statements`", True, id="code-span"),
    pytest.param("10 Statements", True, id="other-case"),
    pytest.param("more than 10\nstatements", True, id="soft-wrap"),
    pytest.param("**more than 10\nstatements**", True, id="wrapped-bold"),
    pytest.param("- more than 10\n  statements", True, id="list-item"),
    pytest.param("| 10 statements |\n|---|", True, id="table-cell"),
    pytest.param("Reduce complexity ≤10", False, id="no-unit"),
    pytest.param("10 lines of setup", False, id="other-unit"),
    pytest.param("more than 10\n\nstatements", False, id="two-paragraphs"),
    pytest.param("110 statements", False, id="longer-number"),
    pytest.param("1.10 statements", False, id="decimal"),
    pytest.param("9 statements", False, id="other-value"),
    pytest.param("the function-size limit", False, id="named"),
]


@pytest.mark.parametrize("prose, is_reported", PROSE_SHAPES)
def test_the_scan_reports_a_written_threshold(
    prose: str, is_reported: bool
) -> None:
    found = threshold_quotes(prose_blocks(prose), [STATEMENT_LIMIT])
    assert bool(found) == is_reported


def test_prose_names_a_parameter_limit_by_its_synonym() -> None:
    """The rule sentence says "parameters", and prose says
    "arguments"."""
    blocks = prose_blocks("Takes 5 arguments.")
    found = threshold_quotes(blocks, [PARAMETER_LIMIT])
    assert found == [ThresholdQuote(1, "5 arguments")]


def test_a_wrapped_copy_is_reported_on_the_line_its_value_is_on() -> None:
    """A copy that a wrap splits is reported once, on the line that
    holds its value, and reads as one line."""
    blocks = prose_blocks("# Size\n\nKeep it short:\nmore than 10\nsteps.")
    found = threshold_quotes(blocks, [STATEMENT_LIMIT])
    assert found == [ThresholdQuote(4, "10 steps")]


# Each row is one shape of code block with a copy inside it. The oracle
# is CommonMark: every line of a block is code, and the line after the
# block is prose, so only the copy after it is reported.
CODE_BLOCKS = [
    pytest.param("```\n10 statements\n```", id="backticks"),
    pytest.param("~~~\n10 statements\n~~~", id="tildes"),
    pytest.param("    10 statements\n", id="indented"),
    pytest.param(
        # The shape of docs/git/workflow.md's example issue: a shorter
        # fence inside a longer one does not close it.
        "````markdown\n```\n10 statements\n```\n````",
        id="nested-fence",
    ),
]


@pytest.mark.parametrize("code_block", CODE_BLOCKS)
def test_the_scan_skips_a_code_block(code_block: str) -> None:
    markdown = f"Text.\n\n{code_block}\nHolds 10 steps."
    found = threshold_quotes(prose_blocks(markdown), [STATEMENT_LIMIT])
    assert found == [ThresholdQuote(markdown.count("\n") + 1, "10 steps")]


# Each row is a rule sentence and the noun it counts its parameter in.
UNIT_SHAPES = [
    pytest.param(
        "holds more than {limit} statements.", "statements", id="more-than"
    ),
    pytest.param(
        "spanning {limit} or more functions", "functions", id="or-more"
    ),
]


@pytest.mark.parametrize("sentence, unit", UNIT_SHAPES)
def test_the_unit_is_the_noun_after_the_placeholder(
    sentence: str, unit: str
) -> None:
    assert limit_unit(sentence, "limit") == unit


def test_a_sentence_with_no_noun_after_the_placeholder_is_rejected() -> None:
    with pytest.raises(ValueError):
        limit_unit("Stays below {limit}.", "limit")


def test_the_table_rules_on_both_verdicts() -> None:
    """Fail when the table stops covering one of the two answers."""
    verdicts = [bool(shape.values[1]) for shape in PROSE_SHAPES]
    assert any(verdicts)
    assert not all(verdicts)
