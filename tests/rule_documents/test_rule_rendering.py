"""What a rendering must keep: the table row a cell sits in, and every
code span of the sentence it renders."""

from __future__ import annotations

import cmarkgfm
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from python_quality_analysis.language_derivation import sentence_with_values
from python_quality_analysis.rule_registry import (
    CODE_SPAN_PATTERN,
    ParameterName,
    RegistryRejection,
    rule_sentence_of,
)
from rule_documents.rule_rendering import neutral_sentence, table_cell

PROPERTY_SETTINGS = settings(derandomize=True, max_examples=200)
HEADER = "| ID | Rule |\n|----|----|\n"
LIMIT = ParameterName("limit")

# Line breaks and pipes are the characters that end a row or a cell, so
# the strategy draws them far more often than uniform text would.
CELL_TEXT = st.text(
    alphabet=st.sampled_from("ab |\\\r\n`") | st.characters(codec="utf-8"),
)

# Code spans holding a brace are the fragments a rendering can damage,
# so most fragments hold one. Each sentence reads its one placeholder
# in the prose, so a rejection comes only from the braces in the spans.
SPAN_FRAGMENTS = st.sampled_from(
    [
        " a function",
        " `x`",
        " `{`",
        " `}`",
        " `{}`",
        " `{limit}`",
        ' `f"{limit}"`',
        ' `{"key": value}`',
    ]
)
SENTENCES = st.builds(
    lambda before, after: "".join(["Takes", *before, " {limit}", *after]),
    st.lists(SPAN_FRAGMENTS, max_size=3),
    st.lists(SPAN_FRAGMENTS, max_size=3),
)


@PROPERTY_SETTINGS
@given(CELL_TEXT)
def test_a_cell_keeps_its_row_whole(text: str) -> None:
    # GitHub's renderer decides the verdict: a row that survives renders
    # as the header row plus one body row, each of two cells.
    html = cmarkgfm.github_flavored_markdown_to_html(
        HEADER + f"| H1 | {table_cell(text)} |\n"
    )
    assert html.count("<tr>") == 2
    assert html.count("<td") == 2


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        (
            "A function takes more than {limit} parameters.",
            "A function takes more than `limit` parameters.",
        ),
        (
            "A function opens `{` and takes more than {limit} parameters.",
            "A function opens `{` and takes more than `limit` parameters.",
        ),
        ("A function has no docstring.", "A function has no docstring."),
    ],
)
def test_a_neutral_sentence_shows_each_placeholder_as_its_name(
    sentence: str, expected: str
) -> None:
    assert neutral_sentence(sentence) == expected


@PROPERTY_SETTINGS
@given(SENTENCES)
def test_an_accepted_sentence_keeps_every_code_span(sentence: str) -> None:
    try:
        accepted = rule_sentence_of(sentence, [LIMIT])
    except RegistryRejection:
        assume(False)
    renderings = (
        neutral_sentence(accepted),
        sentence_with_values(accepted, {LIMIT: 7}),
    )
    # A count, not membership: an untouched copy of a repeated span
    # would hide a damaged one.
    for span in CODE_SPAN_PATTERN.findall(accepted):
        for rendering in renderings:
            assert rendering.count(span) == accepted.count(span)
