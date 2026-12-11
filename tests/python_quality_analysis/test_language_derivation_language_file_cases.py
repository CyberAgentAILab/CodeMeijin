"""Every language file case, decided by the package loader.

``spec/registry_validation_cases/language_file_cases.json`` is a
decision table a reviewer approved: one candidate language file per
case, the verdict it must get, and the sentence its rejection must
state. The oracle is the case, so nothing expected here is computed by
the loader under test.

Each candidate is read against the registry the table names, loaded by
the package's own general-layer loader, and then checked for absent
example files, as the schema's reading of the table does. A rejected
case must raise ``ValueError`` whose message is the source followed by
the case's ``rejection``.
"""

from __future__ import annotations

import json

import pytest

from python_quality_analysis.language_derivation import (
    language_file_from_json_text,
    reject_an_absent_example,
)
from python_quality_analysis.rule_registry import (
    GeneralLayer,
    general_layer_from_json_text,
)
from spec.validation_case_reader import (
    REPOSITORY_ROOT,
    LanguageCase,
    language_cases,
    name_of,
    surrounding_smells,
    surrounding_transformations,
)

SOURCE = "python.json"


def surrounding_registry() -> GeneralLayer:
    """Return the registry every case is read against."""
    text = json.dumps(
        {
            "smells": surrounding_smells(),
            "transformations": surrounding_transformations(),
        }
    )
    return general_layer_from_json_text(text, "smell_entry_neighbours.json")


def rejection_of_case(case: LanguageCase) -> str | None:
    """Return the message the loader raises for one case, or
    ``None``."""
    text = json.dumps(case.document)
    try:
        language = language_file_from_json_text(
            text, SOURCE, surrounding_registry()
        )
        reject_an_absent_example(language, REPOSITORY_ROOT, SOURCE)
    except ValueError as rejection:
        return str(rejection)
    return None


def expected_message_of(case: LanguageCase) -> str | None:
    """Return the case's rejection behind the source, or ``None``."""
    if case.rejection is None:
        return None
    return f"{SOURCE}: {case.rejection}"


@pytest.mark.parametrize("case", language_cases(), ids=name_of)
def test_a_case_loads_or_names_its_source_and_rejection(
    case: LanguageCase,
) -> None:
    """An accepted case loads; a rejected one raises the case's
    sentence."""
    assert rejection_of_case(case) == expected_message_of(case)


def test_text_that_is_not_json_names_its_source() -> None:
    """A syntax error names the file, not only a line and a column."""
    with pytest.raises(ValueError, match=r"^a\.json: invalid JSON: "):
        language_file_from_json_text("{", "a.json", surrounding_registry())


def test_a_top_level_value_that_is_not_an_object_names_its_type() -> None:
    """The message names the JSON type the author wrote."""
    with pytest.raises(ValueError) as rejection:
        language_file_from_json_text("[]", "a.json", surrounding_registry())
    expected = "a.json: expected a JSON object, got an array"
    assert str(rejection.value) == expected
