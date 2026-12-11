"""Differential test: the package's language layer against the schema.

``spec/rule_registry.py`` is the normative schema of a language file and
of the rules it derives, and
``python_quality_analysis.language_derivation`` is the loader the
checker ships. The two are run on the same candidate and must agree:
both reject it, or both accept it, build equal records, and derive equal
rules from them.

The language file cases hold at most one defect each. The tests below
reach the rest by editing an accepted case: every candidate one edit
away is enumerated, and candidates several edits away are sampled, so a
candidate can hold several defects, a field of the wrong JSON type, or
an entry whose key is itself malformed.

Only the verdict is compared on a rejection, not the message. With two
defects in one candidate the schema states no order in which they are
reported, and the case table already fixes the wording for a single
defect.
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

import pytest
from fake_rule_ids import fake_smell_id
from hypothesis import given
from hypothesis import strategies as st
from python_source_strategies import PROPERTY_SETTINGS

from python_quality_analysis import language_derivation as package_layer
from python_quality_analysis import rule_registry as package_loader
from spec import rule_registry as schema
from spec.validation_case_reader import (
    LANGUAGE_NAMES,
    REPOSITORY_ROOT,
    JsonObject,
    language_cases,
    surrounding_smells,
    surrounding_transformations,
)

RULES_DIRECTORY = REPOSITORY_ROOT / "rules"
SHIPPED_GENERAL_LAYER = RULES_DIRECTORY / "quality_rules.json"
SHIPPED_LANGUAGE_FILES = [
    RULES_DIRECTORY / f"{language}.json" for language in LANGUAGE_NAMES
]
SURROUNDING_DOCUMENT = {
    "smells": surrounding_smells(),
    "transformations": surrounding_transformations(),
}


def smell_ids_where(status: str, has_parameters: bool) -> list[str]:
    """Return the surrounding registry's smells in one role, in file
    order.

    The inputs below name rules by the role they play, read from the
    registry file itself rather than from either loader under test.
    """
    return [
        smell_id
        for smell_id, entry in SURROUNDING_DOCUMENT["smells"].items()
        if isinstance(entry, dict)
        and entry["status"] == status
        and ("parameters" in entry) == has_parameters
    ]


def has_fix_reference(smell_id: str) -> bool:
    """Return whether a surrounding smell names a transformation."""
    entry = SURROUNDING_DOCUMENT["smells"][smell_id]
    return isinstance(entry, dict) and bool(entry.get("fix_ref"))


PARAMETERIZED, SECOND_PARAMETERIZED = smell_ids_where("active", True)[:2]
UNPARAMETERIZED_RULES = smell_ids_where("active", False)
# A rule without a parameter that carries a fix reference, and one that
# carries none.
WITH_FIX = next(
    smell_id
    for smell_id in UNPARAMETERIZED_RULES
    if has_fix_reference(smell_id)
)
WITHOUT_FIX = next(
    smell_id
    for smell_id in UNPARAMETERIZED_RULES
    if not has_fix_reference(smell_id)
)
RETIRED = smell_ids_where("retired", False)[0]
UNKNOWN = fake_smell_id("Z9")
MALFORMED = fake_smell_id("X1")

# A marker meaning "remove the field", which no JSON value can spell.
REMOVED = object()

H1_DIRECTORY = "examples/quality-analysis/smell_h1_excessive_parameters"
C4_DIRECTORY = "examples/quality-analysis/smell_c4_delegation_chain"
H1_VIOLATION = f"{H1_DIRECTORY}/violation_six_positional.py"
H1_COMPLIANT = f"{H1_DIRECTORY}/compliant_six_positional.py"
C4_VIOLATION = f"{C4_DIRECTORY}/violation_chain_of_three.py"
C4_COMPLIANT = f"{C4_DIRECTORY}/compliant_chain_of_three.py"

# Per top-level field, values that pass and values that fail, including
# the wrong JSON type, so the edits reach each rejection and the paths
# between.
FIELD_VALUES: Mapping[str, list[object]] = {
    "paths": [
        ["**/*.py"],
        ["**/*.ts"],
        ["examples/**/*.py", "**/*.py"],
        ["**/*.{py,ts}"],
        [],
        ["**/*.py", "**/*.py"],
        [1],
        "**/*.py",
    ],
    "required_rules": [
        [PARAMETERIZED, WITH_FIX, WITHOUT_FIX],
        [PARAMETERIZED, SECOND_PARAMETERIZED, WITH_FIX, WITHOUT_FIX],
        [PARAMETERIZED],
        [WITHOUT_FIX],
        [],
        [PARAMETERIZED, PARAMETERIZED],
        [UNKNOWN],
        [RETIRED],
        ["smell"],
        [4],
        PARAMETERIZED,
    ],
    "checked_rules": [
        [],
        [PARAMETERIZED],
        [PARAMETERIZED, WITH_FIX],
        [SECOND_PARAMETERIZED],
        [WITHOUT_FIX],
        [PARAMETERIZED, PARAMETERIZED],
        [1],
        PARAMETERIZED,
    ],
    "parameters": [{}, [], PARAMETERIZED],
    "examples": [{}, [], PARAMETERIZED],
    "conventions": [{}, [], "Line length"],
    "guideline_version": ["10.1.0", "", 10, None],
    "levels": [{}, [], "warn"],
    "language": ["python"],
}

# Per object field, the keys an edit sets and the values it sets them
# to.
MEMBER_KEYS: Mapping[str, list[str]] = {
    "parameters": [
        PARAMETERIZED,
        SECOND_PARAMETERIZED,
        WITH_FIX,
        MALFORMED,
        "smell",
    ],
    "examples": [
        PARAMETERIZED,
        WITH_FIX,
        SECOND_PARAMETERIZED,
        WITHOUT_FIX,
        MALFORMED,
    ],
    "conventions": ["Line length", "Imports", ""],
    "levels": [PARAMETERIZED, WITH_FIX, WITHOUT_FIX, MALFORMED],
}
MEMBER_VALUES: Mapping[str, list[object]] = {
    "parameters": [
        {"parameter_limit": 5},
        {"nesting_limit": 3},
        {"parameter_limit": 0},
        {"parameter_limit": True},
        {"parameter_limit": "five"},
        {"parameter_limit": 5, "line_limit": 80},
        {},
        [],
        5,
    ],
    "examples": [
        [H1_VIOLATION, H1_COMPLIANT],
        [C4_VIOLATION, C4_COMPLIANT],
        [H1_VIOLATION],
        [H1_COMPLIANT],
        [H1_COMPLIANT, H1_COMPLIANT],
        [],
        [f"{H1_DIRECTORY}/violation_absent.py", H1_COMPLIANT],
        ["../outside/violation_x.py", H1_COMPLIANT],
        ["C:/violation_x.py", H1_COMPLIANT],
        ["..\\outside\\violation_x.py", H1_COMPLIANT],
        ["examples/violation_x.ts", H1_COMPLIANT],
        [3],
        H1_VIOLATION,
    ],
    "conventions": [
        "at most 79 characters (PEP 8)",
        "no `*` import",
        "",
        f"{PARAMETERIZED} applies here",
        "an *emphasised* statement",
        3,
        None,
    ],
    "levels": ["error", "warn", "off", "Warn", "", 1, None],
}


class LanguageEdit(NamedTuple):
    """One top-level field, or one member of an object field, set or
    removed.

    ``key`` is ``None`` for an edit to the field itself.
    """

    field: str
    key: str | None
    value: object


EVERY_EDIT = [
    *(
        LanguageEdit(field, None, value)
        for field, values in FIELD_VALUES.items()
        for value in [*values, REMOVED]
    ),
    *(
        LanguageEdit(field, key, value)
        for field, keys in MEMBER_KEYS.items()
        for key in keys
        for value in [*MEMBER_VALUES[field], REMOVED]
    ),
]


class Outcome(NamedTuple):
    """What one loader makes of a candidate, with the classes it built.

    Records of two ``NamedTuple`` classes compare equal as plain tuples,
    so the class names are kept beside them and compared too.
    """

    language: object
    derived_rules: tuple[object, ...]
    record_classes: tuple[str, ...]


def record_classes_of(
    language: object, rules: tuple[object, ...]
) -> tuple[str, ...]:
    """Return the class name of the language file and of each derived
    rule."""
    return tuple(type(record).__name__ for record in (language, *rules))


def base_document() -> JsonObject:
    """Return a fresh copy of the first accepted case's language
    file."""
    accepted = next(
        case for case in language_cases() if case.rejection is None
    )
    # A JSON round trip is the deep copy, and it keeps the candidate
    # within the values a language file can spell.
    copied: JsonObject = json.loads(json.dumps(accepted.document))
    return copied


def member_container(document: JsonObject, field: str) -> JsonObject:
    """Return the object a member edit writes into, making one if
    needed."""
    container = document.get(field)
    if isinstance(container, dict):
        return container
    made: JsonObject = {}
    document[field] = made
    return made


def edited_document(edits: list[LanguageEdit]) -> Mapping[str, object]:
    """Return the accepted case with every edit applied in order."""
    document = base_document()
    for edit in edits:
        target = (
            document
            if edit.key is None
            else member_container(document, edit.field)
        )
        name = edit.field if edit.key is None else edit.key
        target.pop(name, None)
        if edit.value is not REMOVED:
            target[name] = json.loads(json.dumps(edit.value))
    return document


def schema_outcome(
    document: Mapping[str, object], general: schema.GeneralLayer
) -> Outcome | None:
    """Return the schema's records for a document, or ``None`` if
    rejected."""
    try:
        language = schema.language_file_of(document, general)
        schema.reject_an_absent_example(language, REPOSITORY_ROOT)
    except schema.RegistryRejection:
        return None
    rules = schema.derived_rules_of(general, language)
    return Outcome(language, rules, record_classes_of(language, rules))


def package_outcome(
    document: Mapping[str, object], general: package_loader.GeneralLayer
) -> Outcome | None:
    """Return the package's records for a document, or ``None``."""
    try:
        language = package_layer.language_file_from_json_text(
            json.dumps(document), "candidate.json", general
        )
        package_layer.reject_an_absent_example(
            language, REPOSITORY_ROOT, "candidate.json"
        )
    except ValueError:
        return None
    rules = package_layer.derived_rules_of(general, language)
    return Outcome(language, rules, record_classes_of(language, rules))


SCHEMA_SURROUNDING = schema.general_layer_of(SURROUNDING_DOCUMENT)
PACKAGE_SURROUNDING = package_loader.general_layer_from_json_text(
    json.dumps(SURROUNDING_DOCUMENT), "smell_entry_neighbours.json"
)


def disagreement_of(edits: list[LanguageEdit]) -> list[LanguageEdit] | None:
    """Return the edits when the two disagree on the candidate they
    make."""
    document = edited_document(edits)
    expected = schema_outcome(document, SCHEMA_SURROUNDING)
    actual = package_outcome(document, PACKAGE_SURROUNDING)
    if actual == expected:
        return None
    return edits


def test_every_single_edit_is_decided_alike() -> None:
    """Every candidate one edit away from an accepted case, enumerated.

    One edit is the shape that isolates a single missing check, and the
    space is finite, so it is walked whole rather than sampled.
    """
    outcomes = [disagreement_of([edit]) for edit in EVERY_EDIT]
    assert [edits for edits in outcomes if edits is not None] == []


def test_the_edits_reach_both_verdicts() -> None:
    """The enumeration is worth nothing if every edit gets one
    verdict."""
    verdicts = {
        schema_outcome(edited_document([edit]), SCHEMA_SURROUNDING) is None
        for edit in EVERY_EDIT
    }
    assert verdicts == {True, False}


@PROPERTY_SETTINGS
@given(st.lists(st.sampled_from(EVERY_EDIT), min_size=2, max_size=4))
def test_several_edits_are_decided_alike(edits: list[LanguageEdit]) -> None:
    """Both reject a candidate, or both build and derive the same
    records."""
    assert disagreement_of(edits) is None


def shipped_outcomes(path: Path) -> tuple[Outcome | None, Outcome | None]:
    """Return what the schema and the package make of one shipped
    file."""
    general_text = SHIPPED_GENERAL_LAYER.read_text(encoding="utf-8")
    document = json.loads(path.read_text(encoding="utf-8"))
    schema_general = schema.general_layer_of(json.loads(general_text))
    package_general = package_loader.general_layer_from_json_text(
        general_text, SHIPPED_GENERAL_LAYER.name
    )
    return (
        schema_outcome(document, schema_general),
        package_outcome(document, package_general),
    )


def test_the_shipped_language_files_load_the_same_in_both() -> None:
    """The files the checker ships are candidates both must accept."""
    outcomes = [shipped_outcomes(path) for path in SHIPPED_LANGUAGE_FILES]
    assert all(expected is not None for expected, _ in outcomes)
    assert [actual for _, actual in outcomes] == [
        expected for expected, _ in outcomes
    ]


def shipped_documents(languages: tuple[Path, ...]) -> list[JsonObject]:
    """Return the parsed text of each named shipped language file."""
    return [json.loads(path.read_text("utf-8")) for path in languages]


def schema_rejects_an_unadopted_smell(languages: tuple[Path, ...]) -> bool:
    """Return whether the schema finds an active rule none of them
    adopts."""
    general_text = SHIPPED_GENERAL_LAYER.read_text(encoding="utf-8")
    general = schema.general_layer_of(json.loads(general_text))
    loaded = [
        schema.language_file_of(document, general)
        for document in shipped_documents(languages)
    ]
    try:
        schema.reject_an_unadopted_smell(general, loaded)
    except schema.RegistryRejection:
        return True
    return False


def package_rejects_an_unadopted_smell(languages: tuple[Path, ...]) -> bool:
    """Return whether the package finds an active rule none of them
    adopts."""
    general_text = SHIPPED_GENERAL_LAYER.read_text(encoding="utf-8")
    general = package_loader.general_layer_from_json_text(
        general_text, SHIPPED_GENERAL_LAYER.name
    )
    loaded = [
        package_layer.language_file_of(document, general)
        for document in shipped_documents(languages)
    ]
    try:
        package_layer.reject_an_unadopted_smell(
            general, loaded, SHIPPED_GENERAL_LAYER.name
        )
    except ValueError:
        return True
    return False


# Every subset of the shipped files, the empty one included: a subset
# leaves out a language, so it can leave a rule unadopted that the whole
# set adopts.
LANGUAGE_SUBSETS = [
    subset
    for size in range(len(SHIPPED_LANGUAGE_FILES) + 1)
    for subset in itertools.combinations(SHIPPED_LANGUAGE_FILES, size)
]


@pytest.mark.parametrize(
    "languages",
    LANGUAGE_SUBSETS,
    ids=lambda subset: "+".join(path.stem for path in subset) or "none",
)
def test_an_unadopted_smell_is_decided_alike(
    languages: tuple[Path, ...],
) -> None:
    """Both find an unadopted rule in the same subsets of the files."""
    assert package_rejects_an_unadopted_smell(
        languages
    ) == schema_rejects_an_unadopted_smell(languages)


def test_no_language_at_all_leaves_a_rule_unadopted() -> None:
    """The subsets reach a rejection, so the comparison can fail."""
    assert schema_rejects_an_unadopted_smell(()) is True
