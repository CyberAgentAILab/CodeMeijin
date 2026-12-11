"""The general layer of the rule registry, read from JSON text.

``rules/quality_rules.json`` states the guideline's rule set and names
no language. This module turns the text of that file into typed records,
or raises ``ValueError`` naming the file. It reads no file itself: text
in, a record or an error out, so every rejection is testable without
writing one.

``spec/rule_registry.py`` is the normative schema this loader
implements, and where the two disagree the schema is right.
``tests/python_quality_analysis/test_rule_registry_differential.py``
holds this module to the schema, and the decision tables in ``spec/``
state the wording of every rejection.

The schema cannot ship with the package: ``spec/`` is not part of the
wheel, and the contracts it states with ``deal`` need a library the
checker does not depend on. So the contracts here are ``assert``
statements.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Literal, NamedTuple

# --- Identifiers ------------------------------------------------------
#
# Each identifier is a distinct subclass of ``str``, so a function
# taking a smell ID cannot be handed a transformation ID. They are
# classes rather than ``NewType`` aliases because a counterexample
# search (CrossHair) cannot build a ``NewType`` inside a generic such as
# ``frozenset[SmellId]``.


class SmellId(str):
    """The ID of one smell, such as ``SMELL-H1``."""


class TransformationId(str):
    """The ID of one transformation, such as ``T14``."""


class Measure(str):
    """The name of the quantity a rule counts."""


class ParameterName(str):
    """The name of one threshold a measure is compared against."""


class Version(str):
    """The release a retired smell was retired in."""


class RuleSentence(str):
    """The sentence a rule is stated in, placeholders included."""


class SmellName(str):
    """The name a smell's heading shows after its ID."""


class FixSentence(str):
    """The sentence that says how to remove a violation."""


Severity = Literal["CRITICAL", "HIGH", "MEDIUM"]


class ParameterType(StrEnum):
    """The declared type of one parameter; every parameter is a
    count."""

    POSITIVE_INTEGER = "positive_integer"


SMELL_ID_PATTERN = re.compile(r"SMELL-[CHM][0-9]+")
TRANSFORMATION_ID_PATTERN = re.compile(r"T[0-9]+")
LOWER_SNAKE_PATTERN = re.compile(r"[a-z][a-z0-9_]*")
VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")

SEVERITY_OF_LETTER: Mapping[str, Severity] = {
    "C": "CRITICAL",
    "H": "HIGH",
    "M": "MEDIUM",
}
SEVERITY_LETTER_POSITION = len("SMELL-")

# Inside a code span a digit, a brace or an asterisk is literal text, so
# the checks that read a sentence as prose read it with every span
# removed.
CODE_SPAN_PATTERN = re.compile(r"`[^`]*`")
PLACEHOLDER_PATTERN = re.compile(r"\{([^{}]*)\}")
EMPHASIS_PATTERN = re.compile(r"[*_]")
DIGIT_PATTERN = re.compile(r"[0-9]")
# GitHub Flavored Markdown ends a line at each of these, and nowhere
# else.
LINE_BREAK_PATTERN = re.compile(r"\r\n|\r|\n")
# ( ) and / render as themselves in a heading, and both GitHub and
# Zensical drop them from the anchor. The rest must give one anchor
# on both: GitHub turns each space into "-"; Zensical joins runs of
# spaces and "-" into one "-", so each needs a word on either side.
# Markdown such as a link, an HTML tag, an entity or a closing "#"
# renders as other text, so no other mark is allowed.
SMELL_NAME_MARK_PATTERN = re.compile(r"[()/]")
SMELL_NAME_PATTERN = re.compile(r"[A-Za-z0-9]+(?:[ -][A-Za-z0-9]+)*")

TOP_LEVEL_KEYS = ("smells", "transformations")
SMELL_FIELDS = (
    "status",
    "name",
    "severity",
    "rule",
    "fix",
    "measure",
    "parameters",
    "fix_ref",
    "retired_in",
    "absorbed_by",
)
TRANSFORMATION_FIELDS = ("name", "trigger")
FIELDS_ONLY_A_RETIRED_ENTRY_HOLDS = ("retired_in", "absorbed_by")
FIELDS_ONLY_AN_ACTIVE_ENTRY_HOLDS = (
    "name",
    "severity",
    "rule",
    "fix",
    "measure",
    "parameters",
    "fix_ref",
)
ACTIVE_ENTRY = "an active entry"
RETIRED_ENTRY = "a retired entry"
TRANSFORMATION_ENTRY = "a transformation entry"

# A rejected file is JSON someone wrote, so the message names the JSON
# type they typed rather than the Python type it parsed to.
JSON_TYPE_NAMES = {
    type(None): "null",
    bool: "a boolean",
    int: "a number",
    float: "a number",
    str: "a string",
    list: "an array",
}


class RegistryRejection(ValueError):
    """A defect in the registry, stated as the schema's sentence alone.

    ``general_layer_from_json_text`` puts the source in front, so the
    sentence is written once and a reader still learns which file it is
    in.
    """


# --- Records ----------------------------------------------------------


class MeasuredQuantity(NamedTuple):
    """The quantity a rule counts, with the parameters it is compared
    to."""

    measure: Measure
    parameters: Mapping[ParameterName, ParameterType]


class ActiveSmell(NamedTuple):
    """A rule the guideline asserts.

    ``quantity`` is ``None`` on a rule whose verdict rests on a
    judgement rather than a count. The severity is not a member: the
    letter in the ID is the severity, and ``severity_of`` reads it.
    """

    smell_id: SmellId
    name: SmellName
    rule: RuleSentence
    quantity: MeasuredQuantity | None
    fix: FixSentence
    fix_ref: tuple[TransformationId, ...]


class RetiredSmell(NamedTuple):
    """An ID whose rule is no longer enforced, kept so nothing reuses
    it."""

    smell_id: SmellId
    retired_in: Version
    absorbed_by: SmellId | None


SmellEntry = ActiveSmell | RetiredSmell


class Transformation(NamedTuple):
    """One rewrite that fixes a violation."""

    transformation_id: TransformationId
    name: str
    trigger: str


class GeneralLayer(NamedTuple):
    """``rules/quality_rules.json``: every smell and every
    transformation."""

    smells: Mapping[SmellId, SmellEntry]
    transformations: Mapping[TransformationId, Transformation]


# --- Scalar values ----------------------------------------------------


def matched_text(
    value: object, pattern: re.Pattern[str], sentence: str
) -> str:
    """Return ``value`` when it is a string ``pattern`` matches in full.

    Example:
        >>> matched_text("T4", TRANSFORMATION_ID_PATTERN, "not an ID")
        'T4'
        >>> matched_text(4, TRANSFORMATION_ID_PATTERN, "not an ID")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
not an ID
    """
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise RegistryRejection(sentence)
    return value


def severity_of(smell_id: SmellId) -> Severity:
    """Return the severity the letter in a smell ID means.

    Example:
        >>> severity_of(SmellId("SMELL-C4"))
        'CRITICAL'
    """
    letter = smell_id[SEVERITY_LETTER_POSITION:][:1]
    if letter not in SEVERITY_OF_LETTER:
        raise RegistryRejection(
            f"{smell_id!r} carries no severity letter at position"
            f" {SEVERITY_LETTER_POSITION}"
        )
    return SEVERITY_OF_LETTER[letter]


def version_of(value: object) -> Version:
    """Return the release a retirement names.

    Example:
        >>> version_of("9.0")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
retired_in must read <major>.<minor>.<patch>; got 9.0
    """
    if not isinstance(value, str) or VERSION_PATTERN.fullmatch(value) is None:
        raise RegistryRejection(
            f"retired_in must read <major>.<minor>.<patch>; got {value}"
        )
    return Version(value)


def parameter_type_of(value: object) -> ParameterType:
    """Return the declared type of one parameter.

    Example:
        >>> parameter_type_of("count")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
parameter type must be positive_integer; got count
    """
    if value != ParameterType.POSITIVE_INTEGER:
        raise RegistryRejection(
            f"parameter type must be positive_integer; got {value}"
        )
    return ParameterType.POSITIVE_INTEGER


# --- Reading one field of a parsed object -----------------------------


def object_field(
    candidate: Mapping[str, object], name: str
) -> Mapping[str, object]:
    """Return the JSON object a field holds.

    Example:
        >>> object_field({"smells": []}, "smells")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
smells is missing
    """
    value = candidate.get(name)
    if not isinstance(value, Mapping):
        raise RegistryRejection(f"{name} is missing")
    return {str(key): member for key, member in value.items()}


def text_field(
    candidate: Mapping[str, object], name: str, entry_kind: str
) -> str:
    """Return the string a required field holds.

    Example:
        >>> text_field({}, "rule", ACTIVE_ENTRY)
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
rule is required on an active entry
    """
    value = candidate.get(name)
    if not isinstance(value, str):
        raise RegistryRejection(f"{name} is required on {entry_kind}")
    return value


def string_array_field(
    candidate: Mapping[str, object], name: str
) -> list[str]:
    """Return the array of strings a field holds.

    A member is checked rather than converted with ``str``: a JSON
    number turned into text would look like a well-formed name.

    Example:
        >>> string_array_field({"fix_ref": ["T4", 4]}, "fix_ref")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
every entry of fix_ref is a string
    """
    value = candidate.get(name)
    if not isinstance(value, list):
        raise RegistryRejection(f"{name} is missing")
    members = [member for member in value if isinstance(member, str)]
    if len(members) != len(value):
        raise RegistryRejection(f"every entry of {name} is a string")
    return members


def reject_a_repeat(values: Sequence[str], field_name: str) -> None:
    """Reject a repeated entry in a field whose entries are distinct.

    Example:
        >>> reject_a_repeat(["T4", "T4"], "fix_ref")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
fix_ref names T4 twice
    """
    repeated = [
        value
        for position, value in enumerate(values)
        if value in values[:position]
    ]
    if repeated:
        raise RegistryRejection(f"{field_name} names {repeated[0]} twice")


def reject_unknown_fields(
    candidate: Mapping[str, object], known: Sequence[str]
) -> None:
    """Reject a field the schema does not define, so a typo fails
    loudly."""
    unknown = [name for name in candidate if name not in known]
    if unknown:
        raise RegistryRejection(f"unrecognised field: {unknown[0]}")


def reject_forbidden_fields(
    candidate: Mapping[str, object],
    forbidden: Sequence[str],
    entry_kind: str,
) -> None:
    """Reject a field this kind of entry may not hold."""
    present = [name for name in forbidden if name in candidate]
    if present:
        raise RegistryRejection(f"{present[0]} is forbidden on {entry_kind}")


# --- The rule sentence ------------------------------------------------


def prose_of(sentence: str) -> str:
    """Return the sentence with every code span removed.

    Example:
        >>> prose_of("A dict whose keys are `__init__`'s 3 fields")
        "A dict whose keys are 's 3 fields"
    """
    return CODE_SPAN_PATTERN.sub("", sentence)


def reject_placeholder_in_code_span(sentence: str, field_name: str) -> None:
    """Reject text in braces inside a code span, or across one.

    The checks read placeholders from the prose, but a rendering
    replaces a placeholder wherever it stands, code spans included, so
    the two must find the same placeholders.
    """
    if PLACEHOLDER_PATTERN.findall(sentence) != PLACEHOLDER_PATTERN.findall(
        prose_of(sentence)
    ):
        raise RegistryRejection(
            f"{field_name} carries text in braces inside or across a code"
            " span; a rendering would replace it"
        )


def reject_emphasis(prose: str, field_name: str) -> None:
    """Reject an emphasis marker; each rendering site adds its own."""
    if EMPHASIS_PATTERN.search(PLACEHOLDER_PATTERN.sub("", prose)):
        raise RegistryRejection(
            f"{field_name} must carry no emphasis marker outside a code"
            " span; each site adds its own"
        )


def reject_marks_outside_placeholders(prose: str, field_name: str) -> None:
    """Reject a stray brace, then a digit, outside every placeholder.

    A digit is a number the sentence states itself, which a language
    file could not override: one ID would then state two limits.
    """
    outside = PLACEHOLDER_PATTERN.sub("", prose)
    if "{" in outside or "}" in outside:
        raise RegistryRejection(
            f"{field_name} carries a brace that is not part of a placeholder"
        )
    if DIGIT_PATTERN.search(outside):
        raise RegistryRejection(
            f"{field_name} must state no number; a language file supplies"
            " every value"
        )


def reject_unknown_or_repeated_placeholders(
    read: Sequence[str], declared: Sequence[ParameterName], field_name: str
) -> None:
    """Reject a placeholder no parameter backs, and a parameter read
    twice.

    A rendering substitutes each value once per placeholder, so a
    placeholder no parameter backs stays a hole in every rendering.
    """
    if any(name not in declared for name in read):
        raise RegistryRejection(
            f"{field_name} reads a placeholder this entry declares no"
            " parameter for"
        )
    repeated = [name for name in declared if read.count(name) > 1]
    if repeated:
        raise RegistryRejection(
            f"{field_name} reads the parameter {repeated[0]} more than once"
        )


def reject_placeholder_mismatch(
    prose: str, declared: Sequence[ParameterName]
) -> None:
    """Reject a placeholder no parameter backs, and a parameter read
    twice.

    A rendering substitutes one language's values into the sentence, so
    each declared parameter is read exactly once.
    """
    read = PLACEHOLDER_PATTERN.findall(prose)
    reject_unknown_or_repeated_placeholders(read, declared, "rule")
    unread = [name for name in declared if name not in read]
    if unread:
        raise RegistryRejection(
            f"rule reads no placeholder for the declared parameter {unread[0]}"
        )


def rule_sentence_of(
    sentence: str, declared: Sequence[ParameterName]
) -> RuleSentence:
    """Return the rule sentence once every check on its prose has
    passed.

    Example:
        >>> rule_sentence_of(
        ...     "A function takes more than {limit} parameters.",
        ...     [ParameterName("limit")],
        ... )
        'A function takes more than {limit} parameters.'
        >>> too_specific = "A function takes more than 5 parameters."
        >>> rule_sentence_of(too_specific, [])
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
rule must state no number; a language file supplies every value
    """
    if not sentence:
        raise RegistryRejection("rule must not be empty")
    reject_placeholder_in_code_span(sentence, "rule")
    prose = prose_of(sentence)
    reject_emphasis(prose, "rule")
    reject_marks_outside_placeholders(prose, "rule")
    reject_placeholder_mismatch(prose, declared)
    return RuleSentence(sentence)


def fix_sentence_of(
    sentence: str, declared: Sequence[ParameterName]
) -> FixSentence:
    """Return the fix sentence once every check on its prose has passed.

    The checks are the rule sentence's, and a declared parameter may go
    unread: "split the function by phase" holds whatever the limit is.

    Example:
        >>> fix_sentence_of("Split the function by phase.", [])
        'Split the function by phase.'
    """
    if not sentence:
        raise RegistryRejection("fix must not be empty")
    reject_placeholder_in_code_span(sentence, "fix")
    prose = prose_of(sentence)
    reject_emphasis(prose, "fix")
    reject_marks_outside_placeholders(prose, "fix")
    reject_unknown_or_repeated_placeholders(
        PLACEHOLDER_PATTERN.findall(prose), declared, "fix"
    )
    return FixSentence(sentence)


# --- One smell entry --------------------------------------------------


def parameter_declarations_of(
    entry: Mapping[str, object],
) -> Mapping[ParameterName, ParameterType]:
    """Return the parameters a measure declares, name to declared
    type."""
    declarations = object_field(entry, "parameters")
    if not declarations:
        raise RegistryRejection(
            "parameters must declare at least one parameter"
        )
    return {
        ParameterName(
            matched_text(
                name,
                LOWER_SNAKE_PATTERN,
                "parameter name must match [a-z][a-z0-9_]*",
            )
        ): parameter_type_of(declared)
        for name, declared in declarations.items()
    }


def measured_quantity_of(
    entry: Mapping[str, object],
) -> MeasuredQuantity | None:
    """Return what an active entry counts, or ``None`` if it counts
    nothing.

    Example:
        >>> unmeasured = {"rule": "A comment says what, not why."}
        >>> measured_quantity_of(unmeasured)
        >>> measured_quantity_of({"measure": "lines"})
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
a measure declares at least one parameter; a quantity nothing is \
compared against decides no verdict
    """
    if "measure" not in entry and "parameters" in entry:
        raise RegistryRejection(
            "parameters is permitted only on an entry that declares a measure"
        )
    if "measure" not in entry:
        return None
    if "parameters" not in entry:
        raise RegistryRejection(
            "a measure declares at least one parameter; a quantity nothing"
            " is compared against decides no verdict"
        )
    measure = matched_text(
        entry["measure"],
        LOWER_SNAKE_PATTERN,
        "measure must match [a-z][a-z0-9_]*",
    )
    return MeasuredQuantity(Measure(measure), parameter_declarations_of(entry))


def declared_parameter_names(
    quantity: MeasuredQuantity | None,
) -> list[ParameterName]:
    """Return the parameters a rule declares; none where it counts
    nothing.

    Example:
        >>> declared_parameter_names(None)
        []
    """
    if quantity is None:
        return []
    return list(quantity.parameters)


def fix_references_of(
    entry: Mapping[str, object],
) -> tuple[TransformationId, ...]:
    """Return the transformations that fix a smell, the first choice
    first.

    Order carries meaning, so the value is a sequence rather than a set.
    """
    if "fix_ref" not in entry:
        return ()
    named = string_array_field(entry, "fix_ref")
    if not named:
        raise RegistryRejection(
            "fix_ref is present and names no transformation"
        )
    reject_a_repeat(named, "fix_ref")
    return tuple(
        TransformationId(
            matched_text(
                value,
                TRANSFORMATION_ID_PATTERN,
                "fix_ref must be a transformation ID, not a document anchor",
            )
        )
        for value in named
    )


def reject_a_wrong_severity(
    smell_id: SmellId, entry: Mapping[str, object]
) -> None:
    """Reject a severity absent, outside the vocabulary, or against the
    ID.

    The file states the severity for a reader, and the letter in the ID
    decides it; a file where the two disagree states two severities.
    """
    stated = entry.get("severity")
    if stated is None:
        raise RegistryRejection("severity is required on an active entry")
    if stated not in SEVERITY_OF_LETTER.values():
        raise RegistryRejection(
            f"severity must be CRITICAL, HIGH or MEDIUM; got {stated}"
        )
    if stated != severity_of(smell_id):
        letter = smell_id[SEVERITY_LETTER_POSITION]
        raise RegistryRejection(
            f"{smell_id} declares {stated} but the {letter} in the ID"
            f" means {severity_of(smell_id)}"
        )


def smell_name_of(name: str) -> SmellName:
    """Return the name a smell's heading shows, once it fits a heading.

    A document writes the heading from the ID and the name, and builds
    every link to that heading from the same two values, so the name
    must hold words, only marks that render as themselves, and no
    spacing that GitHub and Zensical turn into different anchors.

    Example:
        >>> smell_name_of("What/How Comment")
        'What/How Comment'
        >>> smell_name_of("Deep - Call Chain")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
name must be words of letters and digits with one space or one - \
between words, once ( ) / are removed; any other mark or spacing can \
change the anchor of its heading
    """
    if not name:
        raise RegistryRejection("name must not be empty")
    words = SMELL_NAME_MARK_PATTERN.sub("", name)
    if SMELL_NAME_PATTERN.fullmatch(words) is None:
        raise RegistryRejection(
            "name must be words of letters and digits with one space or"
            " one - between words, once ( ) / are removed; any other mark"
            " or spacing can change the anchor of its heading"
        )
    return SmellName(name)


def active_smell_of(
    smell_id: SmellId, entry: Mapping[str, object]
) -> ActiveSmell:
    """Return the active smell an entry states."""
    reject_forbidden_fields(
        entry, FIELDS_ONLY_A_RETIRED_ENTRY_HOLDS, ACTIVE_ENTRY
    )
    reject_a_wrong_severity(smell_id, entry)
    name = smell_name_of(text_field(entry, "name", ACTIVE_ENTRY))
    quantity = measured_quantity_of(entry)
    declared = declared_parameter_names(quantity)
    rule = rule_sentence_of(text_field(entry, "rule", ACTIVE_ENTRY), declared)
    fix = fix_sentence_of(text_field(entry, "fix", ACTIVE_ENTRY), declared)
    fix_ref = fix_references_of(entry)
    return ActiveSmell(smell_id, name, rule, quantity, fix, fix_ref)


def retired_smell_of(
    smell_id: SmellId, entry: Mapping[str, object]
) -> RetiredSmell:
    """Return the retired smell an entry states.

    ``absorbed_by`` is read as text here and checked against the whole
    registry later, because the smell it names may come after this one.
    """
    reject_forbidden_fields(
        entry, FIELDS_ONLY_AN_ACTIVE_ENTRY_HOLDS, RETIRED_ENTRY
    )
    if "retired_in" not in entry:
        raise RegistryRejection("retired_in is required on a retired entry")
    retired_in = version_of(entry["retired_in"])
    absorbed_by = entry.get("absorbed_by")
    if absorbed_by is None:
        return RetiredSmell(smell_id, retired_in, None)
    return RetiredSmell(smell_id, retired_in, SmellId(str(absorbed_by)))


def smell_entry_of(
    smell_id: SmellId, entry: Mapping[str, object]
) -> SmellEntry:
    """Return the active or retired smell one entry of ``smells``
    states.

    The two kinds are the whole state space, so a third status is
    rejected rather than carried to a consumer that has no case for it.
    """
    reject_unknown_fields(entry, SMELL_FIELDS)
    if "status" not in entry:
        raise RegistryRejection("status is required on every entry")
    if entry["status"] == "active":
        return active_smell_of(smell_id, entry)
    if entry["status"] == "retired":
        return retired_smell_of(smell_id, entry)
    raise RegistryRejection(
        f"status must be active or retired; got {entry['status']}"
    )


def smells_of(entries: Mapping[str, object]) -> Mapping[SmellId, SmellEntry]:
    """Return every entry of ``smells``, in the order the file states
    them."""
    smells: dict[SmellId, SmellEntry] = {}
    for key in entries:
        smell_id = SmellId(
            matched_text(
                key,
                SMELL_ID_PATTERN,
                "smell key does not match SMELL-[CHM][0-9]+",
            )
        )
        smells[smell_id] = smell_entry_of(smell_id, object_field(entries, key))
    return smells


# --- One transformation entry -----------------------------------------


def transformation_text(entry: Mapping[str, object], field_name: str) -> str:
    """Return one filled, unemphasised sentence of a transformation.

    An empty ``name`` would head the page and every link to it with no
    words after the ID, and an empty ``trigger`` says nothing about when
    to rewrite.
    """
    value = text_field(entry, field_name, TRANSFORMATION_ENTRY)
    if not value:
        raise RegistryRejection(f"{field_name} must not be empty")
    reject_emphasis(prose_of(value), field_name)
    return value


def transformations_of(
    entries: Mapping[str, object],
) -> Mapping[TransformationId, Transformation]:
    """Return every entry of ``transformations``."""
    transformations: dict[TransformationId, Transformation] = {}
    for key in entries:
        transformation_id = TransformationId(
            matched_text(
                key,
                TRANSFORMATION_ID_PATTERN,
                "transformation key does not match T[0-9]+",
            )
        )
        entry = object_field(entries, key)
        reject_unknown_fields(entry, TRANSFORMATION_FIELDS)
        transformations[transformation_id] = Transformation(
            transformation_id,
            transformation_text(entry, "name"),
            transformation_text(entry, "trigger"),
        )
    return transformations


# --- References between entries ---------------------------------------


def reject_unknown_fix_references(
    smells: Mapping[SmellId, SmellEntry],
    transformations: Mapping[TransformationId, Transformation],
) -> None:
    """Reject a ``fix_ref`` naming a transformation the registry
    lacks."""
    unknown = [
        named
        for entry in smells.values()
        if isinstance(entry, ActiveSmell)
        for named in entry.fix_ref
        if named not in transformations
    ]
    if unknown:
        raise RegistryRejection(
            f"fix_ref must be a key of transformations; {unknown[0]} is not"
            " one"
        )


def reject_absorption_by_no_active_smell(
    smells: Mapping[SmellId, SmellEntry],
) -> None:
    """Reject an ``absorbed_by`` naming no smell, or a retired one."""
    successors = [
        entry.absorbed_by
        for entry in smells.values()
        if isinstance(entry, RetiredSmell) and entry.absorbed_by is not None
    ]
    for successor in successors:
        if successor not in smells:
            raise RegistryRejection(
                "absorbed_by must name a smell in the registry;"
                f" {successor} is absent"
            )
        if isinstance(smells[successor], RetiredSmell):
            raise RegistryRejection(
                f"absorbed_by must name an active smell; {successor} is"
                " retired"
            )


def reject_a_parameter_name_two_smells_declare(
    smells: Mapping[SmellId, SmellEntry],
) -> None:
    """Reject a parameter name that two active smells declare.

    ``RuleThresholds`` has one field per name, so a shared name would
    hand one rule's detector the other rule's threshold.
    """
    declarations = [
        (name, entry.smell_id)
        for entry in smells.values()
        if isinstance(entry, ActiveSmell)
        for name in declared_parameter_names(entry.quantity)
    ]
    declarer_of: dict[ParameterName, SmellId] = {}
    for name, smell_id in declarations:
        if name in declarer_of:
            raise RegistryRejection(
                "a parameter name must belong to one active smell;"
                f" {name} is declared by {declarer_of[name]} and"
                f" {smell_id}"
            )
        declarer_of[name] = smell_id


def general_layer_of(document: Mapping[str, object]) -> GeneralLayer:
    """Return the general layer a parsed document states, or raise.

    Example:
        >>> general_layer_of({"smells": {}, "transformations": {}})
        GeneralLayer(smells={}, transformations={})
        >>> general_layer_of({"smells": {}})
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
transformations is missing
    """
    reject_unknown_fields(document, TOP_LEVEL_KEYS)
    smells = smells_of(object_field(document, "smells"))
    transformations = transformations_of(
        object_field(document, "transformations")
    )
    reject_unknown_fix_references(smells, transformations)
    reject_absorption_by_no_active_smell(smells)
    reject_a_parameter_name_two_smells_declare(smells)
    assert all(
        named in transformations
        for entry in smells.values()
        if isinstance(entry, ActiveSmell)
        for named in entry.fix_ref
    )
    return GeneralLayer(smells, transformations)


def document_of(text: str) -> Mapping[str, object]:
    """Return the JSON object ``text`` holds.

    Example:
        >>> document_of("[]")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
expected a JSON object, got an array
    """
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as unparseable:
        raise RegistryRejection(f"invalid JSON: {unparseable}") from None
    if not isinstance(parsed, dict):
        found = JSON_TYPE_NAMES.get(type(parsed), type(parsed).__name__)
        raise RegistryRejection(f"expected a JSON object, got {found}")
    return parsed


def general_layer_from_json_text(text: str, source: str) -> GeneralLayer:
    """Return the general layer JSON text states, or raise naming the
    source.

    Public because it is the pure part of loading: nothing here reads a
    file, so a caller decides where the text comes from.

    Example:
        >>> text = '{"smells": {"SMELL-X1": {}}, "transformations": {}}'
        >>> path = "rules/quality_rules.json"
        >>> general_layer_from_json_text(text, path)
        Traceback (most recent call last):
        ValueError: rules/quality_rules.json: smell key does not match \
SMELL-[CHM][0-9]+
    """
    try:
        return general_layer_of(document_of(text))
    except RegistryRejection as rejection:
        raise ValueError(f"{source}: {rejection}") from None


def reject_a_rule_naming_a_language(
    general: GeneralLayer, language_names: Sequence[str], source: str
) -> None:
    """Reject a name, rule or fix that names a language, naming the
    source.

    The languages that adopt a rule are the ones whose files name it, so
    a name, rule or fix naming one can disagree with them. Which names
    are forbidden is the set of language files, not a fact about one
    entry, so a caller passes it.

    Example:
        >>> document = {"smells": {}, "transformations": {}}
        >>> general = general_layer_of(document)
        >>> reject_a_rule_naming_a_language(
        ...     general, ["python"], "a.json")
    """
    sentences = [
        (entry.smell_id, field_name, prose_of(sentence).casefold())
        for entry in general.smells.values()
        if isinstance(entry, ActiveSmell)
        for field_name, sentence in (
            ("name", entry.name),
            ("rule", entry.rule),
            ("fix", entry.fix),
        )
    ]
    for smell_id, field_name, prose in sentences:
        named = [name for name in language_names if name.casefold() in prose]
        if named:
            raise ValueError(
                f"{source}: {smell_id}'s {field_name} names the language"
                f" {named[0]}; the languages that adopt it are the ones whose"
                " files name it"
            )
