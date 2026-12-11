"""The shipped registry files as plain JSON, for tests to choose inputs.

A test that needs a real rule in some role, such as an active rule or
a rule the checker reports, selects it here rather than naming it. The
files are read with ``json.loads`` and not through the loader, so a
loader defect cannot change the inputs of the tests that check it.
"""

import json
from pathlib import Path

from spec.validation_case_reader import JsonObject, JsonValue

RULES_DIRECTORY = Path(__file__).resolve().parents[1] / "rules"


def registry_document(file_name: str) -> JsonObject:
    """Return one file of ``rules/`` as the JSON object it spells.

    Example:
        >>> "smells" in registry_document("quality_rules.json")
        True
    """
    text = (RULES_DIRECTORY / file_name).read_text(encoding="utf-8")
    document: JsonValue = json.loads(text)
    if not isinstance(document, dict):
        raise TypeError(f"rules/{file_name} is not a JSON object")
    return document


def member_object(document: JsonObject, key: str, source: str) -> JsonObject:
    """Return the object a document holds under ``key``."""
    member = document[key]
    if not isinstance(member, dict):
        raise TypeError(f"{source}: {key} is not a JSON object")
    return member


GENERAL_DOCUMENT = registry_document("quality_rules.json")
PYTHON_DOCUMENT = registry_document("python.json")


def smell_entries() -> dict[str, JsonObject]:
    """Return every smell entry of ``rules/quality_rules.json`` by
    ID."""
    smells = member_object(GENERAL_DOCUMENT, "smells", "quality_rules.json")
    return {
        smell_id: member_object(smells, smell_id, "quality_rules.json")
        for smell_id in smells
    }


def python_checked_rules() -> list[str]:
    """Return the rules ``rules/python.json`` says the checker
    reports."""
    checked = PYTHON_DOCUMENT["checked_rules"]
    if not isinstance(checked, list):
        raise TypeError("python.json: checked_rules is not a JSON array")
    return [str(rule_id) for rule_id in checked]


def transformation_ids() -> list[str]:
    """Return every transformation ID of
    ``rules/quality_rules.json``."""
    transformations = member_object(
        GENERAL_DOCUMENT, "transformations", "quality_rules.json"
    )
    return list(transformations)
