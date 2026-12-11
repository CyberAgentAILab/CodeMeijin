"""The cases of the two registry case files, as every consumer reads
them.

``spec/registry_validation_cases/smell_entry_cases.json`` and
``spec/registry_validation_cases/language_file_cases.json`` state one
candidate per case, written as JSON exactly as a registry file spells
it: a smell case holds the entry under test, and a language case holds
the whole language file. Every consumer of the case files — the schema's
own tests and the tests of each loader held to it — reads the cases
through this module, so they all build the same candidate from the same
case.

Each case is read once into a ``SmellCase`` or a ``LanguageCase``, so a
test reads a named, typed attribute and never a string key. The
candidate itself stays JSON: a rejected case holds a candidate the
schema refuses, so no type narrower than ``JsonObject`` is true of every
candidate. For the same reason a case's ``smell_id`` is a plain ``str``
— a ``SmellId`` means an ID the schema has already read, and some cases
hold a malformed one on purpose.

It holds no verdict. What a candidate should get is the case's
``rejection``, and what it does get is the answer of the code under
test.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SPEC_DIRECTORY = REPOSITORY_ROOT / "spec"

type JsonValue = (
    None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]
)
type JsonObject = dict[str, JsonValue]


class CaseName(str):
    """The name a case is reported under, unique within its table."""


class SpecSymbol(str):
    """The ``spec/rule_registry.py`` symbol a reviewer reads for a
    verdict."""


class RejectionSentence(str):
    """The sentence a rejection must state, as a reviewer approved
    it."""


class CaseFile(StrEnum):
    """The two case files, named by their path under ``spec/``."""

    SMELL = "registry_validation_cases/smell_entry_cases.json"
    LANGUAGE = "registry_validation_cases/language_file_cases.json"


class Verdict(StrEnum):
    """The two verdicts a case may state."""

    ACCEPTED = "accepted"
    REJECTED = "rejected"


class SmellCase(NamedTuple):
    """One case of the smell table.

    ``rejection`` is ``None`` exactly when the case is accepted, so a
    case cannot be accepted and still name a rejection.
    """

    name: CaseName
    smell_id: str
    entry: JsonObject
    decided_by: SpecSymbol
    rejection: RejectionSentence | None


class LanguageCase(NamedTuple):
    """One case of the language table; ``rejection`` as in
    ``SmellCase``."""

    name: CaseName
    document: JsonObject
    decided_by: SpecSymbol
    rejection: RejectionSentence | None


# The members that hold the candidate, per table.
CANDIDATE_KEYS: Mapping[CaseFile, frozenset[str]] = {
    CaseFile.SMELL: frozenset({"case", "smell_id", "entry"}),
    CaseFile.LANGUAGE: frozenset({"case", "document"}),
}

# The members that hold the verdict. A verdict outside the two has no
# entry, so its case fails the key check rather than reaching no test.
VERDICT_KEYS: Mapping[Verdict, frozenset[str]] = {
    Verdict.ACCEPTED: frozenset({"verdict", "decided_by"}),
    Verdict.REJECTED: frozenset({"verdict", "decided_by", "rejection"}),
}

# The languages the registry holds a file for. A rule sentence naming
# one is rejected, so the set is an input to the check rather than a
# constant of it.
LANGUAGE_NAMES = ("python", "typescript")

# The registry every case is read against, held as a file rather than as
# test code: the schema document states it, so it is part of the cases'
# own specification. Each of its five smells poses something no other
# one can — two are parameterized, one is checked and counts nothing,
# one has no fix reference, and one is retired.
SMELL_ENTRY_NEIGHBOURS_FILE = (
    "registry_validation_cases/smell_entry_neighbours.json"
)


def json_file_object(file_name: str) -> JsonObject:
    """The top-level object of one JSON file under ``spec/``.

    Example:
        >>> sorted(json_file_object(SMELL_ENTRY_NEIGHBOURS_FILE))
        ['smells', 'transformations']
    """
    path = SPEC_DIRECTORY / file_name
    document: JsonValue = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"spec/{file_name}: expected a JSON object")
    return document


def object_member(holder: JsonObject, key: str, location: str) -> JsonObject:
    """The JSON object one member holds.

    Example:
        >>> object_member({"entry": {}}, "entry", "here")
        {}
        >>> object_member({"entry": []}, "entry", "here")
        Traceback (most recent call last):
        ValueError: here: entry is not a JSON object
    """
    value = holder.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"{location}: {key} is not a JSON object")
    return value


def text_member(holder: JsonObject, key: str, location: str) -> str:
    """The string one member holds.

    Example:
        >>> text_member({"case": "whole"}, "case", "here")
        'whole'
        >>> text_member({"case": 1}, "case", "here")
        Traceback (most recent call last):
        ValueError: here: case is not a string
    """
    value = holder.get(key)
    if not isinstance(value, str):
        raise ValueError(f"{location}: {key} is not a string")
    return value


def surrounding_smells() -> JsonObject:
    """Its ``smells`` member, as the candidate document spells it.

    Example:
        >>> sorted(surrounding_smells())
        ['SMELL-C2', 'SMELL-C4', 'SMELL-H1', 'SMELL-H2', 'SMELL-M6']
        >>> surrounding_smells()["SMELL-C4"]["fix_ref"]
        ['T4']
    """
    document = json_file_object(SMELL_ENTRY_NEIGHBOURS_FILE)
    location = f"spec/{SMELL_ENTRY_NEIGHBOURS_FILE}"
    return object_member(document, "smells", location)


def surrounding_transformations() -> JsonObject:
    """Its ``transformations`` member.

    Example:
        >>> sorted(surrounding_transformations())
        ['T14', 'T3', 'T4']
    """
    document = json_file_object(SMELL_ENTRY_NEIGHBOURS_FILE)
    location = f"spec/{SMELL_ENTRY_NEIGHBOURS_FILE}"
    return object_member(document, "transformations", location)


def expected_keys(case: JsonObject, table: CaseFile) -> frozenset[str]:
    """The members a case of one table needs for the verdict it states.

    Example:
        >>> accepted = {"verdict": "accepted"}
        >>> sorted(expected_keys(accepted, CaseFile.SMELL))
        ['case', 'decided_by', 'entry', 'smell_id', 'verdict']
        >>> sorted(expected_keys({"verdict": "x"}, CaseFile.LANGUAGE))
        ['case', 'document']
    """
    verdict_keys = [
        VERDICT_KEYS[verdict]
        for verdict in Verdict
        if case.get("verdict") == verdict
    ]
    return CANDIDATE_KEYS[table].union(*verdict_keys)


def checked_case(raw: JsonValue, table: CaseFile) -> JsonObject:
    """One case, rejected unless it holds exactly what its verdict
    needs.

    A misspelt key would otherwise leave a case that no test reads, and
    the suite would pass with one case fewer.

    Example:
        >>> case = {
        ...     "case": "whole",
        ...     "document": {},
        ...     "verdict": "accepted",
        ...     "decided_by": "language_file_of",
        ... }
        >>> checked_case(case, CaseFile.LANGUAGE) == case
        True
        >>> checked_case({**case, "decided": "x"}, CaseFile.LANGUAGE)
        Traceback (most recent call last):
        ValueError: \
spec/registry_validation_cases/language_file_cases.json: \
case 'whole' holds ['case', 'decided', 'decided_by', 'document', \
'verdict']; its verdict needs ['case', 'decided_by', 'document', \
'verdict']
    """
    if not isinstance(raw, dict):
        raise ValueError(f"spec/{table}: every case is a JSON object")
    expected = expected_keys(raw, table)
    if set(raw) != expected:
        raise ValueError(
            f"spec/{table}: case {raw.get('case')!r} holds"
            f" {sorted(raw)}; its verdict needs {sorted(expected)}"
        )
    return raw


def rejection_of(case: JsonObject, location: str) -> RejectionSentence | None:
    """The sentence a checked case's rejection must state, if it has
    one.

    ``checked_case`` admits a ``rejection`` member exactly on a rejected
    case, so its presence alone decides the verdict.

    Example:
        >>> rejection_of({"rejection": "paths is missing"}, "here")
        'paths is missing'
        >>> rejection_of({}, "here") is None
        True
    """
    if "rejection" not in case:
        return None
    return RejectionSentence(text_member(case, "rejection", location))


def smell_case_of(raw: JsonValue) -> SmellCase:
    """One case of the smell table, read into its record.

    Example:
        >>> smell_case_of(
        ...     {
        ...         "case": "whole",
        ...         "smell_id": "SMELL-C4",
        ...         "entry": {},
        ...         "verdict": "accepted",
        ...         "decided_by": "general_layer_of",
        ...     }
        ... ).rejection is None
        True
    """
    case = checked_case(raw, CaseFile.SMELL)
    location = f"spec/{CaseFile.SMELL}: case {case.get('case')!r}"
    return SmellCase(
        name=CaseName(text_member(case, "case", location)),
        smell_id=text_member(case, "smell_id", location),
        entry=object_member(case, "entry", location),
        decided_by=SpecSymbol(text_member(case, "decided_by", location)),
        rejection=rejection_of(case, location),
    )


def language_case_of(raw: JsonValue) -> LanguageCase:
    """One case of the language table, read into its record.

    Example:
        >>> language_case_of(
        ...     {
        ...         "case": "c",
        ...         "document": [],
        ...         "verdict": "accepted",
        ...         "decided_by": "language_file_of",
        ...     }
        ... )
        Traceback (most recent call last):
        ValueError: \
spec/registry_validation_cases/language_file_cases.json: \
case 'c': document is not a JSON object
    """
    case = checked_case(raw, CaseFile.LANGUAGE)
    location = f"spec/{CaseFile.LANGUAGE}: case {case.get('case')!r}"
    return LanguageCase(
        name=CaseName(text_member(case, "case", location)),
        document=object_member(case, "document", location),
        decided_by=SpecSymbol(text_member(case, "decided_by", location)),
        rejection=rejection_of(case, location),
    )


def raw_cases_of(table: CaseFile) -> list[JsonValue]:
    """The ``cases`` array of one case file, before any case is read.

    Example:
        >>> len(raw_cases_of(CaseFile.SMELL)) > 0
        True
    """
    document = json_file_object(table)
    cases = document.get("cases")
    if not isinstance(cases, list):
        raise ValueError(f"spec/{table}: expected a cases array")
    return cases


def smell_cases() -> list[SmellCase]:
    """Every case of the smell table.

    Example:
        >>> [case.name for case in smell_cases()][:2]
        ['active_parameterized', 'active_qualitative']
    """
    raw_cases = raw_cases_of(CaseFile.SMELL)
    return [smell_case_of(raw) for raw in raw_cases]


def language_cases() -> list[LanguageCase]:
    """Every case of the language table.

    Example:
        >>> language_cases()[0].name
        'python_requires_and_checks'
    """
    raw_cases = raw_cases_of(CaseFile.LANGUAGE)
    return [language_case_of(raw) for raw in raw_cases]


def name_of(case: SmellCase | LanguageCase) -> str:
    """The case's name, so a failure names the case rather than a
    number.

    Example:
        >>> name_of(smell_cases()[0])
        'active_parameterized'
    """
    return str(case.name)


def rule_sentences() -> list[str]:
    """Every rule sentence the smell table poses, once each, in table
    order.

    A sentence stays a plain ``str``: some are malformed on purpose, and
    a ``RuleSentence`` means one the schema has already read.

    Example:
        >>> rule_sentences()[0]
        'A function takes more than {parameter_limit} parameters.'
    """
    entries = [case.entry for case in smell_cases()]
    sentences = [
        rule for entry in entries if isinstance(rule := entry.get("rule"), str)
    ]
    return list(dict.fromkeys(sentences))


def fix_sentences() -> list[str]:
    """Every fix sentence the smell table poses, once each, in table
    order.

    Example:
        >>> fix_sentences()[0]
        'Split the function by responsibility.'
    """
    entries = [case.entry for case in smell_cases()]
    sentences = [
        fix for entry in entries if isinstance(fix := entry.get("fix"), str)
    ]
    return list(dict.fromkeys(sentences))


def candidate_general_document_of(case: SmellCase) -> JsonObject:
    """The whole general layer one smell case poses.

    The candidate replaces or joins the smells of the surrounding
    registry, because half the rules are cross-references and no entry
    is decidable alone.

    Example:
        A new smell ID joins the five smells:

        >>> joined = candidate_general_document_of(
        ...     SmellCase(CaseName("c"), "SMELL-M9", {},
        ...               SpecSymbol("s"), None)
        ... )
        >>> len(joined["smells"]), joined["smells"]["SMELL-M9"]
        (6, {})

        A smell ID the registry holds replaces that smell:

        >>> replaced = candidate_general_document_of(
        ...     SmellCase(CaseName("c"), "SMELL-H1", {},
        ...               SpecSymbol("s"), None)
        ... )
        >>> len(replaced["smells"]), replaced["smells"]["SMELL-H1"]
        (5, {})
    """
    smells: JsonObject = {**surrounding_smells(), case.smell_id: case.entry}
    return {"smells": smells, "transformations": surrounding_transformations()}
