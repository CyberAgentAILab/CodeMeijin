"""Differential test: the package's registry loader against the schema.

``spec/rule_registry.py`` is the normative schema of the rule registry,
and ``python_quality_analysis.rule_registry`` is the loader the checker
ships. The schema says a loader accepts exactly what its constructors
accept, so the two are run on the same candidate and must agree: both
reject it, or both accept it and build equal records.

The smell entry cases fix the verdict of each candidate they hold, and
each holds at most one defect. The tests below reach the rest by editing
the registry those cases are read against: every candidate one edit away
is enumerated, and candidates several edits away are sampled, so a
candidate can hold several defects, a field of the wrong JSON type, or
an entry whose key is itself malformed.

Only the verdict is compared on a rejection, not the message. With two
defects in one candidate the schema states no order in which they are
reported, and the table already fixes the wording for a single defect.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from fake_rule_ids import fake_smell_id, fake_transformation_id
from hypothesis import given
from hypothesis import strategies as st
from python_source_strategies import PROPERTY_SETTINGS

from python_quality_analysis import rule_registry as package_loader
from spec import rule_registry as schema
from spec.validation_case_reader import (
    LANGUAGE_NAMES,
    fix_sentences,
    rule_sentences,
    surrounding_smells,
    surrounding_transformations,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SHIPPED_GENERAL_LAYER = REPOSITORY_ROOT / "rules" / "quality_rules.json"

# A marker meaning "remove the field", which no JSON value can spell.
REMOVED = object()

# The inputs name rules by the role they play, read from the surrounding
# registry file rather than from either loader under test.
SURROUNDING_SMELLS = surrounding_smells()
ACTIVE_SMELL, RETIRED_SMELL = (
    next(
        smell_id
        for smell_id, entry in SURROUNDING_SMELLS.items()
        if isinstance(entry, dict) and entry["status"] == status
    )
    for status in ("active", "retired")
)
UNKNOWN_SMELL = fake_smell_id("Z9")
KNOWN_TRANSFORMATION, SECOND_TRANSFORMATION, THIRD_TRANSFORMATION = list(
    surrounding_transformations()
)[:3]
UNKNOWN_TRANSFORMATION = fake_transformation_id("99")

# Per field, values that pass and values that fail, including the wrong
# JSON type, so the strategy reaches each rejection and the paths
# between them.
SMELL_FIELD_VALUES: Mapping[str, list[object]] = {
    "status": ["active", "retired", "reserved", None, 1],
    "name": [
        "Deep Call Chain",
        "",
        "**Bold** name",
        "Two\nlines",
        "Deep Call Chain (Python Only)",
        "Deep [Call](target) Chain",
        "Deep Call Chain #",
        "Deep <b>Call</b> Chain",
        "What/How (Pass 2)",
        "   ",
        "Deep  Call",
        3,
        None,
    ],
    "severity": ["CRITICAL", "HIGH", "MEDIUM", "LOW", None, []],
    "rule": [*rule_sentences(), 3, None],
    "fix": [*fix_sentences(), 3, None],
    "measure": ["parameters_in_signature", "Lines", "", 7],
    "parameters": [
        {"parameter_limit": "positive_integer"},
        {"nesting_limit": "positive_integer"},
        {},
        {"Limit": "positive_integer"},
        {"parameter_limit": "count"},
        [],
        "parameter_limit",
    ],
    "fix_ref": [
        [KNOWN_TRANSFORMATION],
        [SECOND_TRANSFORMATION, THIRD_TRANSFORMATION],
        [],
        [KNOWN_TRANSFORMATION, KNOWN_TRANSFORMATION],
        [UNKNOWN_TRANSFORMATION],
        ["#t4-call-chain-flattening"],
        [4],
        "T4",
    ],
    "retired_in": ["9.0.0", "9.0", None, 9],
    "absorbed_by": [ACTIVE_SMELL, RETIRED_SMELL, UNKNOWN_SMELL, None, 5],
    "applies_to": ["python"],
}
TRANSFORMATION_FIELD_VALUES: Mapping[str, list[object]] = {
    "name": ["Call Chain Flattening", "", "**Bold** name", 3],
    "trigger": ["A call chain delegates", "", "_emphasised_", None],
    "fix": ["T4"],
}
SMELL_KEYS = [
    *surrounding_smells(),
    fake_smell_id("M9"),
    fake_smell_id("X1"),
    "smell",
]
TRANSFORMATION_KEYS = [
    *surrounding_transformations(),
    UNKNOWN_TRANSFORMATION,
    "X1",
]
FAMILY_FIELD_VALUES = {
    "smells": SMELL_FIELD_VALUES,
    "transformations": TRANSFORMATION_FIELD_VALUES,
}
FAMILY_KEYS = {"smells": SMELL_KEYS, "transformations": TRANSFORMATION_KEYS}


class FieldEdit(NamedTuple):
    """One field of one entry set to a value, or removed."""

    family: str
    key: str
    field: str
    value: object


EVERY_FIELD_EDIT = [
    FieldEdit(family, key, field, value)
    for family, field_values in FAMILY_FIELD_VALUES.items()
    for key in FAMILY_KEYS[family]
    for field, values in field_values.items()
    for value in [*values, REMOVED]
]


def edited_document(edits: list[FieldEdit]) -> Mapping[str, object]:
    """Return the surrounding registry with every edit applied in
    order."""
    # A JSON round trip is the deep copy, and it keeps the candidate
    # within the values a registry file can spell.
    families: dict[str, dict[str, dict[str, object]]] = json.loads(
        json.dumps(
            {
                "smells": surrounding_smells(),
                "transformations": surrounding_transformations(),
            }
        )
    )
    for edit in edits:
        entry = families[edit.family].setdefault(edit.key, {})
        entry.pop(edit.field, None)
        if edit.value is not REMOVED:
            entry[edit.field] = edit.value
    return families


def schema_outcome(document: Mapping[str, object]) -> object:
    """Return the schema's layer for a document, or ``None`` if
    rejected."""
    try:
        general = schema.general_layer_of(document)
        schema.reject_a_sentence_naming_a_language(general, LANGUAGE_NAMES)
    except schema.RegistryRejection:
        return None
    return general


def package_outcome(document: Mapping[str, object]) -> object:
    """Return the package's layer for a document, or ``None`` if
    rejected."""
    try:
        general = package_loader.general_layer_from_json_text(
            json.dumps(document), "candidate.json"
        )
        package_loader.reject_a_rule_naming_a_language(
            general, LANGUAGE_NAMES, "candidate.json"
        )
    except ValueError:
        return None
    return general


def entry_kinds(outcome: object) -> list[str]:
    """Return the record class of every smell, so kinds are compared
    too.

    Records of two ``NamedTuple`` classes compare equal as plain tuples,
    so equality alone would not notice an active smell read as a retired
    one of the same length.
    """
    if outcome is None:
        return []
    smells: Mapping[str, object] = getattr(outcome, "smells")
    return [type(entry).__name__ for entry in smells.values()]


def disagreement_of(edits: list[FieldEdit]) -> list[FieldEdit] | None:
    """Return the edits when the two disagree on the candidate they
    make."""
    document = edited_document(edits)
    expected = schema_outcome(document)
    actual = package_outcome(document)
    if actual == expected and entry_kinds(actual) == entry_kinds(expected):
        return None
    return edits


def test_every_single_edit_is_decided_alike() -> None:
    """Every candidate one edit away from the registry, enumerated.

    One edit is the shape that isolates a single missing check, and the
    space is finite, so it is walked whole rather than sampled.
    """
    outcomes = [disagreement_of([edit]) for edit in EVERY_FIELD_EDIT]
    assert [edits for edits in outcomes if edits is not None] == []


@PROPERTY_SETTINGS
@given(st.lists(st.sampled_from(EVERY_FIELD_EDIT), min_size=2, max_size=4))
def test_several_edits_are_decided_alike(edits: list[FieldEdit]) -> None:
    """Both reject a candidate, or both build the same records from
    it."""
    assert disagreement_of(edits) is None


def test_the_shipped_general_layer_loads_the_same_in_both() -> None:
    """The file the checker ships is one candidate both must accept."""
    text = SHIPPED_GENERAL_LAYER.read_text(encoding="utf-8")
    expected = schema_outcome(json.loads(text))
    assert expected is not None
    assert package_outcome(json.loads(text)) == expected
