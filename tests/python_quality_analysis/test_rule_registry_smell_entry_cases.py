"""Every smell entry case, decided by the package loader.

``spec/registry_validation_cases/smell_entry_cases.json`` is a decision
table a reviewer approved: one candidate general layer per case, the
verdict it must get, and the sentence its rejection must state. The
oracle is the case, so nothing expected here is computed by the loader
under test.

The loader reads JSON text and names its source, so each candidate is
written out as text and loaded the way ``rules/quality_rules.json`` is,
and a rejected case must raise ``ValueError`` whose message is the
source followed by the case's ``rejection``.
"""

from __future__ import annotations

import json

import pytest

from python_quality_analysis.rule_registry import (
    general_layer_from_json_text,
    reject_a_rule_naming_a_language,
)
from spec.validation_case_reader import (
    LANGUAGE_NAMES,
    SmellCase,
    candidate_general_document_of,
    name_of,
    smell_cases,
)

SOURCE = "rules/quality_rules.json"


def rejection_of_case(case: SmellCase) -> str | None:
    """Return the message the loader raises for one case, or
    ``None``."""
    text = json.dumps(candidate_general_document_of(case))
    try:
        general = general_layer_from_json_text(text, SOURCE)
        reject_a_rule_naming_a_language(general, LANGUAGE_NAMES, SOURCE)
    except ValueError as rejection:
        return str(rejection)
    return None


def expected_message_of(case: SmellCase) -> str | None:
    """The case's rejection behind the source, or ``None`` if
    accepted."""
    if case.rejection is None:
        return None
    return f"{SOURCE}: {case.rejection}"


@pytest.mark.parametrize("case", smell_cases(), ids=name_of)
def test_a_case_loads_or_names_its_source_and_rejection(
    case: SmellCase,
) -> None:
    """An accepted case loads; a rejected one raises the case's
    sentence."""
    assert rejection_of_case(case) == expected_message_of(case)


def test_text_that_is_not_json_names_its_source() -> None:
    """A syntax error names the file, not only a line and a column."""
    with pytest.raises(ValueError, match=r"^a\.json: invalid JSON: "):
        general_layer_from_json_text("{", "a.json")


def test_a_top_level_value_that_is_not_an_object_names_its_type() -> None:
    """The message names the JSON type the author wrote."""
    with pytest.raises(ValueError) as rejection:
        general_layer_from_json_text("null", "a.json")
    assert str(rejection.value) == "a.json: expected a JSON object, got null"
