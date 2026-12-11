"""The reader of the case files rejects a case it would misread.

``spec/validation_case_reader.py`` is in the trust chain between a table
and its tests: a case it let through with a misspelt key would reach no
test, and the suite would pass with one case fewer. Each candidate below
is written by hand, so no expected value comes from the reader.
"""

from __future__ import annotations

import pytest

from spec.validation_case_reader import (
    CaseFile,
    CaseName,
    JsonObject,
    JsonValue,
    LanguageCase,
    RejectionSentence,
    SmellCase,
    SpecSymbol,
    language_case_of,
    smell_case_of,
)

WHOLE_ACCEPTED_SMELL_CASE: JsonObject = {
    "case": "whole",
    "smell_id": "SMELL-C4",
    "entry": {},
    "verdict": "accepted",
    "decided_by": "general_layer_of",
}
WHOLE_REJECTED_LANGUAGE_CASE: JsonObject = {
    "case": "whole",
    "document": {},
    "verdict": "rejected",
    "decided_by": "language_file_of",
    "rejection": "paths is missing",
}

# One defective smell case per way a case can be misread.
MISREAD_SMELL_CASES = (
    pytest.param(
        {**WHOLE_ACCEPTED_SMELL_CASE, "rejection": "unused"},
        id="accepted_with_a_rejection",
    ),
    pytest.param(
        {**WHOLE_ACCEPTED_SMELL_CASE, "verdict": "acepted"},
        id="verdict_misspelt",
    ),
    pytest.param(
        {**WHOLE_ACCEPTED_SMELL_CASE, "decided": "general_layer_of"},
        id="key_misspelt",
    ),
    pytest.param(
        WHOLE_REJECTED_LANGUAGE_CASE, id="language_case_in_the_smell_table"
    ),
    pytest.param({**WHOLE_ACCEPTED_SMELL_CASE, "case": 7}, id="name_not_text"),
    pytest.param(
        {**WHOLE_ACCEPTED_SMELL_CASE, "entry": []}, id="entry_not_an_object"
    ),
    pytest.param(["whole"], id="not_an_object"),
)

# The same for the language table.
MISREAD_LANGUAGE_CASES = (
    pytest.param(
        {
            name: value
            for name, value in WHOLE_REJECTED_LANGUAGE_CASE.items()
            if name != "rejection"
        },
        id="rejected_without_a_rejection",
    ),
    pytest.param(
        {**WHOLE_REJECTED_LANGUAGE_CASE, "rejection": None},
        id="rejection_not_text",
    ),
)


def test_a_whole_smell_case_is_read_into_its_record() -> None:
    """Each member lands in the attribute of the same name."""
    assert smell_case_of(WHOLE_ACCEPTED_SMELL_CASE) == SmellCase(
        name=CaseName("whole"),
        smell_id="SMELL-C4",
        entry={},
        decided_by=SpecSymbol("general_layer_of"),
        rejection=None,
    )


def test_a_whole_language_case_is_read_into_its_record() -> None:
    """A rejected case carries its sentence in ``rejection``."""
    assert language_case_of(WHOLE_REJECTED_LANGUAGE_CASE) == LanguageCase(
        name=CaseName("whole"),
        document={},
        decided_by=SpecSymbol("language_file_of"),
        rejection=RejectionSentence("paths is missing"),
    )


@pytest.mark.parametrize("case", MISREAD_SMELL_CASES)
def test_a_misread_smell_case_names_its_table(case: JsonValue) -> None:
    """The error names the file, so the reader knows which table to
    fix."""
    with pytest.raises(ValueError, match=f"^spec/{CaseFile.SMELL}: "):
        smell_case_of(case)


@pytest.mark.parametrize("case", MISREAD_LANGUAGE_CASES)
def test_a_misread_language_case_names_its_table(case: JsonValue) -> None:
    """The error names the file, so the reader knows which table to
    fix."""
    with pytest.raises(ValueError, match=f"^spec/{CaseFile.LANGUAGE}: "):
        language_case_of(case)
