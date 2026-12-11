"""Language files a test can pass to ``--config``.

Each one is the shipped ``rules/python.json`` with a single edit, so the
file stays valid in every respect but the one a test varies.
"""

import json
from pathlib import Path

SHIPPED_PYTHON_LANGUAGE_FILE = (
    Path(__file__).resolve().parents[2] / "rules" / "python.json"
)
RULE_ID_FIELDS = ("required_rules", "checked_rules")
PER_RULE_FIELDS = ("parameters", "examples", "levels")


def write_language_file(directory: Path, text: str) -> str:
    """Write a language file into ``directory`` and return its path."""
    language_file = directory / "python.json"
    language_file.write_text(text, encoding="utf-8")
    return str(language_file)


def write_language_file_with_value(
    directory: Path, smell_id: str, parameter: str, value: int
) -> str:
    """Write the shipped Python language file with one parameter
    changed."""
    document = json.loads(SHIPPED_PYTHON_LANGUAGE_FILE.read_text("utf-8"))
    document["parameters"][smell_id][parameter] = value
    return write_language_file(directory, json.dumps(document))


def write_language_file_without(directory: Path, smell_id: str) -> str:
    """Write the shipped Python language file with one rule not
    adopted."""
    document = json.loads(SHIPPED_PYTHON_LANGUAGE_FILE.read_text("utf-8"))
    for field in RULE_ID_FIELDS:
        document[field] = [
            rule for rule in document[field] if rule != smell_id
        ]
    for field in PER_RULE_FIELDS:
        document[field].pop(smell_id, None)
    return write_language_file(directory, json.dumps(document))


def write_language_file_for_guideline(directory: Path, version: str) -> str:
    """Write the shipped Python language file stating another guideline
    version."""
    document = json.loads(SHIPPED_PYTHON_LANGUAGE_FILE.read_text("utf-8"))
    document["guideline_version"] = version
    return write_language_file(directory, json.dumps(document))


def write_language_file_for_another_registry(
    directory: Path, version: str
) -> str:
    """Write the shipped Python language file stating another guideline
    version and adopting an ID the current registry has retired."""
    document = json.loads(SHIPPED_PYTHON_LANGUAGE_FILE.read_text("utf-8"))
    document["guideline_version"] = version
    document["required_rules"].append("SMELL-C2")
    return write_language_file(directory, json.dumps(document))


def write_language_file_with_level(
    directory: Path, smell_id: str, level: object
) -> str:
    """Write the shipped Python language file with one rule's level
    changed."""
    document = json.loads(SHIPPED_PYTHON_LANGUAGE_FILE.read_text("utf-8"))
    document["levels"][smell_id] = level
    return write_language_file(directory, json.dumps(document))


def write_language_file_without_levels(directory: Path) -> str:
    """Write the shipped Python language file with no ``levels``
    member, as a copy written before levels existed is."""
    document = json.loads(SHIPPED_PYTHON_LANGUAGE_FILE.read_text("utf-8"))
    del document["levels"]
    return write_language_file(directory, json.dumps(document))
