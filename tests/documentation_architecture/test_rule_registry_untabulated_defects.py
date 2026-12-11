"""The schema's rejections that neither case file can pose.

``spec/registry_validation_cases/smell_entry_cases.json`` holds one
candidate **smell entry** per case, and
``spec/registry_validation_cases/language_file_cases.json`` one
candidate **language file**. Two kinds of defect fall outside both
tables:

- **A transformation entry's members.** A transformation entry has its
  own two members, ``name`` and ``trigger``, so no case of either table
  holds one. ``docs/quality-assessment/rule_registry_schema.md`` says as
  much, and says these checks belong with the schema module's own tests.
- **An argument that can be read only once.** Two checks take an
  ``Iterable`` and read it twice. A table poses a document, never the
  shape of an argument, so a generator reaching one of them is posed
  here.

The oracle is the sentence each case below states, approved by a
reviewer the same way the cases of the two tables were. Nothing here is
read back out of the module.
"""

from __future__ import annotations

import re

import pytest
from fake_rule_ids import fake_smell_id

from spec.rule_registry import (
    ParameterName,
    RegistryRejection,
    Transformation,
    TransformationId,
    general_layer_of,
    reject_a_sentence_naming_a_language,
    reject_placeholders_disagreeing_with_parameters,
    transformation_of,
)
from spec.validation_case_reader import JsonObject

WHOLE_ID = TransformationId("T4")

WHOLE_NAME = "Call Chain Flattening"
WHOLE_TRIGGER = "A call chain delegates without adding value"

# One candidate transformation entry per defect, with the sentence its
# rejection must state.
TRANSFORMATION_DEFECTS: tuple[tuple[JsonObject, str], ...] = (
    ({"trigger": WHOLE_TRIGGER}, "name is required on a transformation entry"),
    ({"name": WHOLE_NAME}, "trigger is required on a transformation entry"),
    ({"name": "", "trigger": WHOLE_TRIGGER}, "name must not be empty"),
    ({"name": WHOLE_NAME, "trigger": ""}, "trigger must not be empty"),
)


@pytest.mark.parametrize(("entry", "rejection"), TRANSFORMATION_DEFECTS)
def test_a_defective_transformation_entry_states_its_rejection(
    entry: JsonObject, rejection: str
) -> None:
    """Each defect of a transformation entry, and the sentence it
    states."""
    with pytest.raises(RegistryRejection, match=f"^{re.escape(rejection)}$"):
        transformation_of(WHOLE_ID, entry)


def test_a_whole_transformation_entry_is_accepted() -> None:
    """The four rejections above are not a blanket refusal of every
    entry."""
    entry = {"name": WHOLE_NAME, "trigger": WHOLE_TRIGGER}
    assert transformation_of(WHOLE_ID, entry) == Transformation(
        WHOLE_ID, WHOLE_NAME, WHOLE_TRIGGER
    )


# A registry whose *second* active smell is the one that names a
# language. The order matters: a check that consumed its names on the
# first entry would reach this one with nothing left to look for.
FIRST_SMELL = fake_smell_id("M98")
SECOND_SMELL = fake_smell_id("M99")
SECOND_SENTENCE_NAMES_A_LANGUAGE: JsonObject = {
    "smells": {
        FIRST_SMELL: {
            "status": "active",
            "name": "What/How Comment",
            "severity": "MEDIUM",
            "rule": "An inline comment states what the code does.",
            "fix": "Rewrite it.",
        },
        SECOND_SMELL: {
            "status": "active",
            "name": "Generic Module or Directory Name",
            "severity": "MEDIUM",
            "rule": "A Python module carries a generic name.",
            "fix": "Rewrite it.",
        },
    },
    "transformations": {},
}


def test_the_placeholder_check_reads_its_parameters_twice() -> None:
    """A declared parameter no placeholder reads is caught from a
    generator.

    The check reads its argument once to look up each placeholder and
    again to look for a parameter no placeholder reads. An argument
    consumed by the first read leaves the second with nothing, and the
    defect passes.
    """
    declared = (
        ParameterName(name) for name in ("parameter_limit", "line_limit")
    )
    sentence = "A function takes more than {parameter_limit} parameters."
    with pytest.raises(RegistryRejection, match="line_limit$"):
        reject_placeholders_disagreeing_with_parameters(sentence, declared)


def test_the_language_name_check_reads_its_names_once_per_entry() -> None:
    """A language named by a later sentence is caught from a
    generator."""
    general = general_layer_of(SECOND_SENTENCE_NAMES_A_LANGUAGE)
    names = (name for name in ("python",))
    with pytest.raises(
        RegistryRejection, match=f"^{SECOND_SMELL}'s rule names"
    ):
        reject_a_sentence_naming_a_language(general, names)
