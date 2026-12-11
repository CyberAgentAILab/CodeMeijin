"""Every case of the two case files, decided by the normative spec
module.

``spec/registry_validation_cases/smell_entry_cases.json`` and
``spec/registry_validation_cases/language_file_cases.json`` are decision
tables a reviewer approved: one case per candidate, the verdict it must
get, and the sentence the rejection must state.
``spec/rule_registry.py`` is the schema those verdicts are read against.

The oracle is the table, not the module. Every expected value below
comes from a case, so nothing here is computed by the code under test,
and a case that disagrees with the module fails without saying which of
the two is wrong — that is a judgement for a reviewer.

Each case is decided by running the whole layer it belongs to: a smell
case is built into a registry holding the four other smells, and a
language case holds a complete language file. A single defect therefore
reaches the verdict through the same path a loader takes, and the
``decided_by`` member names the symbol a reviewer reads to check the
verdict. ``spec/validation_case_reader.py`` reads the cases.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from spec import rule_registry
from spec.rule_registry import (
    GeneralLayer,
    RegistryRejection,
    general_layer_of,
    language_file_of,
    reject_a_sentence_naming_a_language,
    reject_an_absent_example,
)
from spec.validation_case_reader import (
    LANGUAGE_NAMES,
    LanguageCase,
    SmellCase,
    candidate_general_document_of,
    language_cases,
    name_of,
    smell_cases,
    surrounding_smells,
    surrounding_transformations,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def surrounding_registry() -> GeneralLayer:
    """The registry both tables are read against."""
    return general_layer_of(
        {
            "smells": surrounding_smells(),
            "transformations": surrounding_transformations(),
        }
    )


def rejection_of_smell_case(case: SmellCase) -> str | None:
    """What the schema says about one candidate smell entry.

    A registry with one candidate in it decides the case, because half
    the rules are cross-references and no entry is decidable alone.
    """
    try:
        general = general_layer_of(candidate_general_document_of(case))
        reject_a_sentence_naming_a_language(general, LANGUAGE_NAMES)
    except RegistryRejection as rejection:
        return str(rejection)
    return None


def rejection_of_language_case(case: LanguageCase) -> str | None:
    """What the schema says about one candidate language file."""
    try:
        language = language_file_of(case.document, surrounding_registry())
        reject_an_absent_example(language, REPOSITORY_ROOT)
    except RegistryRejection as rejection:
        return str(rejection)
    return None


@pytest.mark.parametrize("case", smell_cases(), ids=name_of)
def test_a_smell_entry_gets_the_verdict_of_its_case(case: SmellCase) -> None:
    """Accepted when the case names no rejection, else rejected with
    it."""
    assert rejection_of_smell_case(case) == case.rejection


@pytest.mark.parametrize("case", language_cases(), ids=name_of)
def test_a_language_file_gets_the_verdict_of_its_case(
    case: LanguageCase,
) -> None:
    """Accepted when the case names no rejection, else rejected with
    it."""
    assert rejection_of_language_case(case) == case.rejection


@pytest.mark.parametrize("cases", (smell_cases(), language_cases()))
def test_every_decided_by_names_a_symbol_of_the_spec(
    cases: list[SmellCase] | list[LanguageCase],
) -> None:
    """``decided_by`` cites the module, so a rename cannot orphan it."""
    for case in cases:
        assert hasattr(rule_registry, case.decided_by), case.name


@pytest.mark.parametrize("cases", (smell_cases(), language_cases()))
def test_every_case_is_named_once(
    cases: list[SmellCase] | list[LanguageCase],
) -> None:
    """A name belongs to one case, so a failure names one candidate."""
    names = [case.name for case in cases]
    assert len(names) == len(set(names))
