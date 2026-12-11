"""The rule registry's normative schema, stated as Python declarations.

``rules/`` holds this guideline's rule set as data in two layers, and
this module states what a well-formed layer is. Every field is a typed
member of a ``NamedTuple``, every closed vocabulary is a ``Literal``,
and every defect a type cannot forbid is one ``RegistryRejection``
raised by one constructor.

``docs/quality-assessment/rule_registry_schema.md`` holds the reasoning
for each decision here. This module holds the decision itself: a loader
accepts exactly what these constructors accept and rejects exactly what
they reject, and where a loader and this module disagree, this module is
right.

Why the schema is a declaration rather than prose
-------------------------------------------------
A schema written as sentences has to be transcribed by hand before
anything checks it — once into a loader, again into the loader's tests —
and two transcriptions of one sentence can disagree with it and with
each other. A declaration is checked by a type checker, and the rules it
cannot carry are checked by the two decision tables beside it.

What a type carries, and what it cannot
---------------------------------------
Four defects the prose schema stated as rules are not expressible here,
so no constructor rejects them and nothing needs to:

- **A closed status.** ``SmellEntry`` is the union ``ActiveSmell |
  RetiredSmell``. A third state is a third member, added deliberately,
  and every consumer that matches on the union is told by the type
  checker that it has a case to answer. No entry carries a ``status``
  field to disagree with its own shape.
- **A field forbidden by a status.** ``ActiveSmell`` declares no
  ``retired_in``, and ``RetiredSmell`` declares no ``rule``. A retired
  entry stating a rule is not a rejected value; it is not a value.
- **A severity contradicting its ID.** The letter in a smell ID means
  the severity, so ``severity_of`` derives it and no member stores it.
  The raw ``severity`` field exists in the file for a reader, and
  ``active_smell_of`` rejects one that disagrees with the letter — but
  once constructed, the contradiction has nowhere to live.
- **A measure without a parameter.** ``MeasuredQuantity`` holds the
  measure and its parameters together, so "present exactly when" is one
  optional member rather than a rule relating two.

What no declaration reaches
---------------------------
Three rules are stated in the schema document for an author and a
reviewer, because no candidate file decides them:

- **The measure belongs to the rule, not to the enforcement.** Whether a
  checker counts the quantity its language declares is a fact about that
  checker's code. ``LanguageFile`` declares no measure, so a language
  cannot state one; that a language's checker computes the declared one
  is checked by the test pairing ``checked_rules`` against the IDs the
  package emits.
- **An ID is never reused, and a proposed ID has no entry.** Both are
  facts about the numbering over time. A registry that reuses a retired
  number is valid on its face and wrong about history.
- **A rule sentence is one sentence.** A sentence boundary in prose
  containing abbreviations is not reliably decidable.
  ``rule_sentence_of`` checks everything else about the sentence.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum
from pathlib import Path, PureWindowsPath
from typing import Literal, NamedTuple

import deal


class RegistryRejection(Exception):
    """A candidate the schema rejects.

    The message is the rejection sentence alone. A loader that reads a
    file prefixes the source, so a reader sees ``rules/python.json:
    paths is missing`` and the sentence is stated in one place.

    >>> try:
    ...     smell_id_of("SMELL-X1")
    ... except RegistryRejection as rejection:
    ...     print(rejection)
    smell key does not match SMELL-[CHM][0-9]+
    """


# --- Identifiers ------------------------------------------------------
#
# Each identifier is a distinct type over ``str``, so a function that
# takes a smell ID cannot be handed a transformation ID, and neither can
# be handed an unvalidated string. The constructor below each one is the
# only way in.
#
# They are subclasses rather than ``NewType`` aliases. A type checker
# reads the two forms with the same strictness, but ``NewType`` builds a
# function, and CrossHair's type unification rejects a function where a
# class belongs — so ``frozenset[SmellId]`` spelled as a ``NewType``
# aborts the search the laws at the foot of this module are stated for.


class SmellId(str):
    """The ID of one smell, as ``smell_id_of`` read it."""


class TransformationId(str):
    """The ID of one transformation, as ``transformation_id_of`` read
    it."""


class Measure(str):
    """The name of the quantity a rule counts."""


class ParameterName(str):
    """The name of one threshold a measure is compared against."""


class Version(str):
    """A registry file's declared version."""


class PathGlob(str):
    """One glob a language file claims files under."""


class SmellName(str):
    """The name a smell's heading shows after its ID."""


class RuleSentence(str):
    """The sentence a rule is stated in, placeholders included."""


class FixSentence(str):
    """The sentence saying how to remove a violation, with
    placeholders."""


class ConventionName(str):
    """The name of one convention a language file states."""


class ConventionStatement(str):
    """What one convention requires."""


class GuidelineVersion(str):
    """The guideline release one language file is written for."""


class ExamplePath(str):
    """A path to one violating or compliant example file."""


Severity = Literal["CRITICAL", "HIGH", "MEDIUM"]
Enforcement = Literal["checker", "reviewer"]


class ParameterType(StrEnum):
    """The declared type of one parameter.

    A ``Literal`` would say the same to a type checker. This is an enum
    because CrossHair cannot build a value of a ``Literal``, and this
    type sits inside a record the searched laws below take as an
    argument.
    """

    POSITIVE_INTEGER = "positive_integer"


class RuleLevel(StrEnum):
    """What a violation of one checked rule does to a checker run.

    ``error`` is reported and fails the run, ``warn`` is reported and
    does not fail it, and ``off`` is not reported. It is an enum for
    the reason ``ParameterType`` gives: it sits inside ``LanguageFile``.
    """

    ERROR = "error"
    WARN = "warn"
    OFF = "off"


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

# A code span makes its content literal text, so every check that reads
# a sentence as prose reads it with the spans removed.
CODE_SPAN_PATTERN = re.compile(r"`[^`]*`")
PLACEHOLDER_PATTERN = re.compile(r"\{([^{}]*)\}")
EMPHASIS_PATTERN = re.compile(r"[*_]")
DIGIT_PATTERN = re.compile(r"[0-9]")
# ( ) and / render as themselves in a heading, and both GitHub and
# Zensical drop them from the anchor. The rest must give one anchor
# on both: GitHub turns each space into "-"; Zensical joins runs of
# spaces and "-" into one "-", so each needs a word on either side.
# Markdown such as a link, an HTML tag, an entity or a closing "#"
# renders as other text, so no other mark is allowed.
SMELL_NAME_MARK_PATTERN = re.compile(r"[()/]")
SMELL_NAME_PATTERN = re.compile(r"[A-Za-z0-9]+(?:[ -][A-Za-z0-9]+)*")

SMELL_ENTRY_FIELDS = (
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
TRANSFORMATION_ENTRY_FIELDS = ("name", "trigger")
GENERAL_LAYER_KEYS = ("smells", "transformations")
LANGUAGE_FILE_KEYS = (
    "paths",
    "required_rules",
    "checked_rules",
    "parameters",
    "examples",
    "conventions",
)
# A member a file may leave out. The schema states its form and compares
# nothing: whether it must match the checker depends on where the file
# came from, which a reader of one file does not know.
GUIDELINE_VERSION_KEY = "guideline_version"
# A file that leaves this member out, or a checked rule it does not
# name, gets DEFAULT_RULE_LEVEL, so a copy of a language file written
# before levels existed keeps failing on every checked rule.
LEVELS_KEY = "levels"
DEFAULT_RULE_LEVEL = RuleLevel.ERROR
OPTIONAL_LANGUAGE_FILE_KEYS = (GUIDELINE_VERSION_KEY, LEVELS_KEY)


def smell_id_of(key: str) -> SmellId:
    """The smell ID a key of ``smells`` names.

    >>> smell_id_of("SMELL-H1")
    'SMELL-H1'
    """
    if SMELL_ID_PATTERN.fullmatch(key) is None:
        raise RegistryRejection("smell key does not match SMELL-[CHM][0-9]+")
    return SmellId(key)


def transformation_id_of(key: str) -> TransformationId:
    """The transformation ID a key of ``transformations`` names.

    >>> transformation_id_of("T14")
    'T14'
    """
    if TRANSFORMATION_ID_PATTERN.fullmatch(key) is None:
        raise RegistryRejection("transformation key does not match T[0-9]+")
    return TransformationId(key)


def severity_of(smell_id: SmellId) -> Severity:
    """The severity the letter in an ID means.

    The letter is the severity rather than a hint about it, so a
    derivation replaces a field two values could disagree in.

    The rejection is stated rather than left to indexing. Every ID the
    loader produced carries the letter, but the type does not say that
    an ID came from the loader, and a counterexample search hands this
    one that did not.

    >>> severity_of(smell_id_of("SMELL-C4"))
    'CRITICAL'
    >>> severity_of(smell_id_of("SMELL-M6"))
    'MEDIUM'
    """
    letter = smell_id[SEVERITY_LETTER_POSITION : SEVERITY_LETTER_POSITION + 1]
    if letter not in SEVERITY_OF_LETTER:
        raise RegistryRejection(
            f"{smell_id!r} carries no severity letter at position"
            f" {SEVERITY_LETTER_POSITION}"
        )
    return SEVERITY_OF_LETTER[letter]


def measure_of(value: object) -> Measure:
    """The quantity a rule counts.

    Which quantities exist is the registry's content, so no vocabulary
    is enumerated here; a second list would be a second place to change.

    >>> measure_of("parameters_in_signature")
    'parameters_in_signature'
    """
    if (
        not isinstance(value, str)
        or LOWER_SNAKE_PATTERN.fullmatch(value) is None
    ):
        raise RegistryRejection("measure must match [a-z][a-z0-9_]*")
    return Measure(value)


def parameter_name_of(value: object) -> ParameterName:
    """The name of one parameter of a measure.

    >>> parameter_name_of("parameter_limit")
    'parameter_limit'
    """
    if (
        not isinstance(value, str)
        or LOWER_SNAKE_PATTERN.fullmatch(value) is None
    ):
        raise RegistryRejection("parameter name must match [a-z][a-z0-9_]*")
    return ParameterName(value)


def version_of(value: object) -> Version:
    """The release a retirement names.

    >>> version_of("9.0.0")
    '9.0.0'
    """
    if not isinstance(value, str) or VERSION_PATTERN.fullmatch(value) is None:
        raise RegistryRejection(
            f"retired_in must read <major>.<minor>.<patch>; got {value}"
        )
    return Version(value)


def parameter_type_of(value: object) -> ParameterType:
    """The declared type of one parameter.

    Every parameter of a measure is a count a measured quantity is
    compared against, so the vocabulary holds one member. Widening it is
    an edit to this module, not a value a registry file introduces.

    >>> parameter_type_of("positive_integer")
    <ParameterType.POSITIVE_INTEGER: 'positive_integer'>
    """
    if value != ParameterType.POSITIVE_INTEGER:
        raise RegistryRejection(
            f"parameter type must be positive_integer; got {value}"
        )
    return ParameterType.POSITIVE_INTEGER


# --- Reading a candidate's fields -------------------------------------
#
# ``json.loads`` produces ``Any``, so every value a constructor reads
# passes through one of these and reaches the typed members as a checked
# shape.


def reject_an_unrecognised_field(
    candidate: Mapping[str, object], permitted: Sequence[str]
) -> None:
    """Reject a field the schema does not define.

    An unrecognised field is rejected rather than ignored, so a
    misspelling fails loudly instead of silently doing nothing.
    """
    for name in candidate:
        if name not in permitted:
            raise RegistryRejection(f"unrecognised field: {name}")


def reject_a_forbidden_field(
    candidate: Mapping[str, object], forbidden: Sequence[str], entry_kind: str
) -> None:
    """Reject a field this entry kind may not carry."""
    for name in forbidden:
        if name in candidate:
            raise RegistryRejection(f"{name} is forbidden on {entry_kind}")


def text_field_of(
    candidate: Mapping[str, object], name: str, entry_kind: str
) -> str:
    """The value of a required string field."""
    value = candidate.get(name)
    if not isinstance(value, str):
        raise RegistryRejection(f"{name} is required on {entry_kind}")
    return value


def mapping_field_of(
    candidate: Mapping[str, object], name: str
) -> Mapping[str, object]:
    """The value of a required object field."""
    value = candidate.get(name)
    if not isinstance(value, Mapping):
        raise RegistryRejection(f"{name} is missing")
    return {str(key): item for key, item in value.items()}


def sequence_field_of(
    candidate: Mapping[str, object], name: str
) -> Sequence[str]:
    """The value of a required array field, whose every member is a
    string.

    Every array in the schema holds strings. The element check belongs
    here rather than to each caller, because a caller that spelled
    ``str(value)`` instead would turn a JSON number into a name that
    looks well formed: ``paths: [1]`` would govern the glob ``1`` rather
    than be rejected.
    """
    value = candidate.get(name)
    if not isinstance(value, list):
        raise RegistryRejection(f"{name} is missing")
    for member in value:
        if not isinstance(member, str):
            raise RegistryRejection(f"every entry of {name} is a string")
    return value


def reject_a_repeat(values: Sequence[str], field_name: str) -> None:
    """Reject a repeated entry in a field whose entries are distinct."""
    for position, value in enumerate(values):
        if value in values[:position]:
            raise RegistryRejection(f"{field_name} names {value} twice")


# --- The rule sentence ------------------------------------------------


def prose_of(sentence: str) -> str:
    """The sentence as a reader's prose: every code span removed.

    Inside a code span the emphasis and digit characters are literal
    text rather than markup, so every check reads this instead of the
    raw string.

    >>> prose_of("A dict return whose keys are `__init__`'s 3 fields")
    "A dict return whose keys are 's 3 fields"
    """
    return CODE_SPAN_PATTERN.sub("", sentence)


def reject_a_placeholder_in_a_code_span(
    sentence: str, field_name: str
) -> None:
    """Reject text in braces inside a code span, or across one.

    The checks read placeholders from the prose, but a rendering
    replaces a placeholder wherever it stands, code spans included. The
    two agree only when they find the same placeholders, so braces
    neither sit inside a span nor open in one span and close in
    another.

    >>> reject_a_placeholder_in_a_code_span("Quote `{` alone.", "rule")
    >>> reject_a_placeholder_in_a_code_span("Quote `f'{x}'`.", "rule")
    Traceback (most recent call last):
    spec.rule_registry.RegistryRejection: rule carries text in braces \
inside or across a code span; a rendering would replace it
    """
    in_the_sentence = PLACEHOLDER_PATTERN.findall(sentence)
    in_the_prose = PLACEHOLDER_PATTERN.findall(prose_of(sentence))
    if in_the_sentence != in_the_prose:
        raise RegistryRejection(
            f"{field_name} carries text in braces inside or across a code"
            " span; a rendering would replace it"
        )


def reject_emphasis_in_a_sentence(prose: str, field_name: str) -> None:
    """Reject an emphasis marker outside a code span.

    The rendering sites disagree about emphasis by design: a checklist
    cell bolds the word a reader scans a table for, and the taxonomy
    italicises the same word in body prose. A source carrying either
    marker forces the other site to render the wrong one, so the source
    carries neither.
    """
    if EMPHASIS_PATTERN.search(PLACEHOLDER_PATTERN.sub("", prose)) is not None:
        raise RegistryRejection(
            f"{field_name} must carry no emphasis marker outside a code span;"
            " each site adds its own"
        )


def reject_a_stray_brace(prose: str, field_name: str) -> None:
    """Reject a brace that opens or closes no placeholder."""
    outside_placeholders = PLACEHOLDER_PATTERN.sub("", prose)
    if "{" in outside_placeholders or "}" in outside_placeholders:
        raise RegistryRejection(
            f"{field_name} carries a brace that is not part of a placeholder"
        )


def reject_a_digit_in_a_sentence(prose: str, field_name: str) -> None:
    """Reject a number the sentence states itself.

    A number in the sentence is a number a language file cannot
    override, so one ID would state two limits with nothing deciding
    which holds.
    """
    if DIGIT_PATTERN.search(PLACEHOLDER_PATTERN.sub("", prose)) is not None:
        raise RegistryRejection(
            f"{field_name} must state no number; a language file supplies"
            " every value"
        )


def reject_an_unknown_or_repeated_placeholder(
    read: Sequence[str], declared: Sequence[ParameterName], field_name: str
) -> None:
    """Reject a placeholder naming no parameter, and a parameter read
    twice.

    A rendering substitutes one language's values once per
    placeholder, so a placeholder no parameter backs stays a hole in
    every rendering."""
    for name in read:
        if name not in declared:
            raise RegistryRejection(
                f"{field_name} reads a placeholder this entry declares no"
                " parameter for"
            )
    for name in declared:
        if read.count(name) > 1:
            raise RegistryRejection(
                f"{field_name} reads the parameter {name} more than once"
            )


def reject_placeholders_disagreeing_with_parameters(
    prose: str, declared: Iterable[ParameterName]
) -> None:
    """Reject a placeholder naming no parameter, and a parameter no
    placeholder reads.

    A rendering substitutes one language's values and produces the whole
    sentence, so every declared parameter is read exactly once and a
    parameter no sentence reads cannot be declared.
    """
    # Materialized once: both checks read it, and a generator argument
    # would be empty by the second one, so the missing-parameter check
    # would pass over every entry.
    names = tuple(declared)
    read = PLACEHOLDER_PATTERN.findall(prose)
    reject_an_unknown_or_repeated_placeholder(read, names, "rule")
    for name in names:
        if read.count(name) == 0:
            raise RegistryRejection(
                f"rule reads no placeholder for the declared parameter {name}"
            )


def rule_sentence_of(
    sentence: str, declared: Iterable[ParameterName]
) -> RuleSentence:
    """The canonical statement of one rule, with its placeholders
    checked.

    Every rendering of the rule quotes this sentence, so no two
    renderings can state a different scope for one rule.

    >>> sentence = "A function takes more than {limit} parameters."
    >>> rule_sentence_of(sentence, ["limit"])
    'A function takes more than {limit} parameters.'
    """
    if not sentence:
        raise RegistryRejection("rule must not be empty")
    reject_a_placeholder_in_a_code_span(sentence, "rule")
    prose = prose_of(sentence)
    reject_emphasis_in_a_sentence(prose, "rule")
    reject_a_stray_brace(prose, "rule")
    reject_a_digit_in_a_sentence(prose, "rule")
    reject_placeholders_disagreeing_with_parameters(prose, declared)
    return RuleSentence(sentence)


def fix_sentence_of(
    sentence: str, declared: Sequence[ParameterName]
) -> FixSentence:
    """The canonical statement of how to remove one rule's violation.

    The fix obeys the rule sentence's checks on prose, for the same
    reasons, with one difference: it may leave a parameter unread. A fix
    such as "split the function by phase" holds whatever the limit is,
    while a fix such as "flatten to at most {depth_limit} levels" needs
    the number.

    >>> fix_sentence_of(
    ...     "Split the function by phase.", [ParameterName("limit")]
    ... )
    'Split the function by phase.'
    """
    if not sentence:
        raise RegistryRejection("fix must not be empty")
    reject_a_placeholder_in_a_code_span(sentence, "fix")
    prose = prose_of(sentence)
    reject_emphasis_in_a_sentence(prose, "fix")
    reject_a_stray_brace(prose, "fix")
    reject_a_digit_in_a_sentence(prose, "fix")
    reject_an_unknown_or_repeated_placeholder(
        PLACEHOLDER_PATTERN.findall(prose), declared, "fix"
    )
    return FixSentence(sentence)


# --- Entries ----------------------------------------------------------


class MeasuredQuantity(NamedTuple):
    """The quantity a rule counts, with the parameters it is compared
    against.

    The two are one member because neither decides anything alone: a
    quantity nothing is compared against reaches no verdict, and a
    threshold is interpretable only with its unit.
    """

    measure: Measure
    parameters: Mapping[ParameterName, ParameterType]


class ActiveSmell(NamedTuple):
    """A rule the guideline asserts.

    ``severity_of`` derives the severity from the ID, and ``quantity``
    is ``None`` on a rule whose verdict rests on a judgement rather than
    a count.
    """

    smell_id: SmellId
    name: SmellName
    rule: RuleSentence
    quantity: MeasuredQuantity | None
    fix: FixSentence
    fix_ref: tuple[TransformationId, ...]


class RetiredSmell(NamedTuple):
    """An ID whose rule is no longer enforced.

    The entry exists so the number keeps its meaning: nothing reuses it,
    and the retired smell's page has a source. It states no rule,
    so it carries no member that could state one.
    """

    smell_id: SmellId
    retired_in: Version
    absorbed_by: SmellId | None


SmellEntry = ActiveSmell | RetiredSmell


class Transformation(NamedTuple):
    """One rewrite that fixes a violation."""

    transformation_id: TransformationId
    name: str
    trigger: str


def declared_parameter_names(
    quantity: MeasuredQuantity | None,
) -> tuple[ParameterName, ...]:
    """The parameters a rule declares; none, where it counts nothing."""
    if quantity is None:
        return ()
    return tuple(quantity.parameters)


def parameter_declarations_of(
    declarations: Mapping[str, object],
) -> Mapping[ParameterName, ParameterType]:
    """The parameters one measure declares, as name to declared type."""
    if not declarations:
        raise RegistryRejection(
            "parameters must declare at least one parameter"
        )
    return {
        parameter_name_of(name): parameter_type_of(declared)
        for name, declared in declarations.items()
    }


def measured_quantity_of(
    entry: Mapping[str, object],
) -> MeasuredQuantity | None:
    """The quantity an active entry counts, or ``None`` where it counts
    none."""
    if "measure" not in entry:
        if "parameters" in entry:
            raise RegistryRejection(
                "parameters is permitted only on an entry that declares"
                " a measure"
            )
        return None
    if "parameters" not in entry:
        raise RegistryRejection(
            "a measure declares at least one parameter; a quantity nothing is"
            " compared against decides no verdict"
        )
    declarations = mapping_field_of(entry, "parameters")
    return MeasuredQuantity(
        measure_of(entry["measure"]), parameter_declarations_of(declarations)
    )


def fix_reference_of(
    entry: Mapping[str, object],
) -> tuple[TransformationId, ...]:
    """The transformations that fix this smell, first the one to reach
    for first.

    Order carries meaning, so the value is a sequence rather than a set:
    reordering it changes what the guideline recommends.
    """
    if "fix_ref" not in entry:
        return ()
    named = sequence_field_of(entry, "fix_ref")
    if not named:
        raise RegistryRejection(
            "fix_ref is present and names no transformation"
        )
    reject_a_repeat(named, "fix_ref")
    return tuple(fix_reference_id_of(value) for value in named)


def fix_reference_id_of(value: str) -> TransformationId:
    """One entry of ``fix_ref``: an ID, never a URL and never a document
    anchor.

    The catalog anchor is derived from the transformation's name when
    the link is generated, so it cannot drift from the heading it points
    at.
    """
    if TRANSFORMATION_ID_PATTERN.fullmatch(value) is None:
        raise RegistryRejection(
            "fix_ref must be a transformation ID, not a document anchor"
        )
    return TransformationId(value)


def reject_severity_disagreeing_with_the_id(
    smell_id: SmellId, entry: Mapping[str, object]
) -> None:
    """Reject a severity absent, outside the vocabulary, or against its
    letter."""
    stated = entry.get("severity")
    if stated is None:
        raise RegistryRejection("severity is required on an active entry")
    if stated not in SEVERITY_OF_LETTER.values():
        raise RegistryRejection(
            f"severity must be CRITICAL, HIGH or MEDIUM; got {stated}"
        )
    if stated != severity_of(smell_id):
        raise RegistryRejection(
            f"{smell_id} declares {stated} but the"
            f" {smell_id[SEVERITY_LETTER_POSITION]} in the ID means"
            f" {severity_of(smell_id)}"
        )


def smell_name_of(value: str) -> SmellName:
    """The name of one smell, as its heading shows it.

    A document generates the heading ``SMELL-H1: Excessive Arguments``
    from the ID and the name, and builds every link to that heading from
    the same two values. An empty name is a heading with no words, any
    mark outside the allowed set can render as other text, and a space
    or "-" without a word on each side gives the heading one anchor on
    GitHub and another on Zensical. Each would leave a link pointing
    at no heading.

    >>> smell_name_of("Excessive Arguments")
    'Excessive Arguments'
    """
    if not value:
        raise RegistryRejection("name must not be empty")
    words = SMELL_NAME_MARK_PATTERN.sub("", value)
    if SMELL_NAME_PATTERN.fullmatch(words) is None:
        raise RegistryRejection(
            "name must be words of letters and digits with one space or"
            " one - between words, once ( ) / are removed; any other mark"
            " or spacing can change the anchor of its heading"
        )
    return SmellName(value)


def active_smell_of(
    smell_id: SmellId, entry: Mapping[str, object]
) -> ActiveSmell:
    """The active entry a candidate states."""
    reject_a_forbidden_field(
        entry, ("retired_in", "absorbed_by"), "an active entry"
    )
    reject_severity_disagreeing_with_the_id(smell_id, entry)
    name = smell_name_of(text_field_of(entry, "name", "an active entry"))
    quantity = measured_quantity_of(entry)
    sentence = text_field_of(entry, "rule", "an active entry")
    rule = rule_sentence_of(sentence, declared_parameter_names(quantity))
    fix = text_field_of(entry, "fix", "an active entry")
    return ActiveSmell(
        smell_id,
        name,
        rule,
        quantity,
        fix_sentence_of(fix, declared_parameter_names(quantity)),
        fix_reference_of(entry),
    )


def retired_smell_of(
    smell_id: SmellId, entry: Mapping[str, object]
) -> RetiredSmell:
    """The retired entry a candidate states."""
    reject_a_forbidden_field(
        entry,
        (
            "name",
            "severity",
            "rule",
            "fix",
            "measure",
            "parameters",
            "fix_ref",
        ),
        "a retired entry",
    )
    if "retired_in" not in entry:
        raise RegistryRejection("retired_in is required on a retired entry")
    absorbed = entry.get("absorbed_by")
    if absorbed is None:
        return RetiredSmell(smell_id, version_of(entry["retired_in"]), None)
    return RetiredSmell(
        smell_id, version_of(entry["retired_in"]), SmellId(str(absorbed))
    )


def status_of(entry: Mapping[str, object]) -> Literal["active", "retired"]:
    """Which of the two entry kinds a candidate states.

    The state space is closed, so a third spelling is rejected rather
    than carried into a consumer that has no case for it.
    """
    if "status" not in entry:
        raise RegistryRejection("status is required on every entry")
    stated = entry["status"]
    if stated == "active":
        return "active"
    if stated == "retired":
        return "retired"
    raise RegistryRejection(f"status must be active or retired; got {stated}")


def smell_entry_of(key: str, entry: Mapping[str, object]) -> SmellEntry:
    """The entry one key of ``smells`` maps to."""
    smell_id = smell_id_of(key)
    reject_an_unrecognised_field(entry, SMELL_ENTRY_FIELDS)
    if status_of(entry) == "active":
        return active_smell_of(smell_id, entry)
    return retired_smell_of(smell_id, entry)


def transformation_sentence_of(
    entry: Mapping[str, object], field_name: str
) -> str:
    """One sentence of a transformation entry: present, filled and
    unemphasised.

    An empty value is rejected rather than carried: an empty name heads
    the transformation's page and every link to it with no words after
    the ID, and an empty trigger says nothing about when to reach for
    the rewrite.
    """
    value = text_field_of(entry, field_name, "a transformation entry")
    if not value:
        raise RegistryRejection(f"{field_name} must not be empty")
    reject_emphasis_in_a_sentence(prose_of(value), field_name)
    return value


def transformation_of(key: str, entry: Mapping[str, object]) -> Transformation:
    """The entry one key of ``transformations`` maps to."""
    transformation_id = transformation_id_of(key)
    reject_an_unrecognised_field(entry, TRANSFORMATION_ENTRY_FIELDS)
    name = transformation_sentence_of(entry, "name")
    trigger = transformation_sentence_of(entry, "trigger")
    return Transformation(transformation_id, name, trigger)


# --- The general layer ------------------------------------------------


class GeneralLayer(NamedTuple):
    """``rules/quality_rules.json``: the rule set, naming no language.

    The two families share one file because they reference each other: a
    smell names the transformations that fix it.
    """

    smells: Mapping[SmellId, SmellEntry]
    transformations: Mapping[TransformationId, Transformation]


def smell_entries_of(
    entries: Mapping[str, object],
) -> Mapping[SmellId, SmellEntry]:
    """Every entry of ``smells``."""
    return {
        smell_id_of(key): smell_entry_of(key, mapping_field_of(entries, key))
        for key in entries
    }


def transformation_entries_of(
    entries: Mapping[str, object],
) -> Mapping[TransformationId, Transformation]:
    """Every entry of ``transformations``."""
    return {
        transformation_id_of(key): transformation_of(
            key, mapping_field_of(entries, key)
        )
        for key in entries
    }


def every_fix_reference(
    smells: Mapping[SmellId, SmellEntry],
) -> tuple[TransformationId, ...]:
    """Every transformation any active smell names, in the order they
    appear."""
    return tuple(
        named
        for entry in smells.values()
        if isinstance(entry, ActiveSmell)
        for named in entry.fix_ref
    )


def reject_a_fix_reference_to_no_transformation(
    smells: Mapping[SmellId, SmellEntry],
    transformations: Mapping[TransformationId, Transformation],
) -> None:
    """Reject a ``fix_ref`` naming a transformation the registry does
    not hold."""
    for named in every_fix_reference(smells):
        if named not in transformations:
            raise RegistryRejection(
                f"fix_ref must be a key of transformations; {named} is not one"
            )


def reject_an_absorption_by_no_active_smell(
    smells: Mapping[SmellId, SmellEntry],
) -> None:
    """Reject an ``absorbed_by`` naming no smell, or one that is itself
    retired."""
    for entry in smells.values():
        if not isinstance(entry, RetiredSmell) or entry.absorbed_by is None:
            continue
        successor = smells.get(entry.absorbed_by)
        if successor is None:
            raise RegistryRejection(
                "absorbed_by must name a smell in the registry;"
                f" {entry.absorbed_by} is absent"
            )
        if isinstance(successor, RetiredSmell):
            raise RegistryRejection(
                "absorbed_by must name an active smell;"
                f" {entry.absorbed_by} is retired"
            )


def reject_a_parameter_declared_by_two_smells(
    smells: Mapping[SmellId, SmellEntry],
) -> None:
    """Reject a parameter name that two active smells declare.

    A checker and a reader of a rendered rule both find a parameter by
    its name alone, so a name two rules share names neither of them.
    """
    declarations = [
        (name, smell_id)
        for smell_id, entry in smells.items()
        if isinstance(entry, ActiveSmell) and entry.quantity is not None
        for name in entry.quantity.parameters
    ]
    first_declarer: dict[ParameterName, SmellId] = {}
    for name, smell_id in declarations:
        if name in first_declarer:
            raise RegistryRejection(
                "a parameter name must belong to one active smell;"
                f" {name} is declared by {first_declarer[name]}"
                f" and {smell_id}"
            )
        first_declarer[name] = smell_id


def general_layer_of(document: Mapping[str, object]) -> GeneralLayer:
    """The general layer a candidate document states."""
    reject_an_unrecognised_field(document, GENERAL_LAYER_KEYS)
    smells = smell_entries_of(mapping_field_of(document, "smells"))
    transformations = transformation_entries_of(
        mapping_field_of(document, "transformations")
    )
    reject_a_fix_reference_to_no_transformation(smells, transformations)
    reject_an_absorption_by_no_active_smell(smells)
    reject_a_parameter_declared_by_two_smells(smells)
    return GeneralLayer(smells, transformations)


def active_smells_of(general: GeneralLayer) -> Mapping[SmellId, ActiveSmell]:
    """Every smell the guideline asserts."""
    return {
        smell_id: entry
        for smell_id, entry in general.smells.items()
        if isinstance(entry, ActiveSmell)
    }


def quantity_of(
    general: GeneralLayer, smell_id: SmellId
) -> MeasuredQuantity | None:
    """The quantity one active rule counts."""
    entry = active_smells_of(general).get(smell_id)
    if entry is None:
        return None
    return entry.quantity


def measured_rules_among(
    smell_ids: frozenset[SmellId], general: GeneralLayer
) -> frozenset[SmellId]:
    """Those of the given IDs whose rule counts a quantity, so needs a
    value."""
    return frozenset(
        smell_id
        for smell_id in smell_ids
        if quantity_of(general, smell_id) is not None
    )


# --- A language's derivation file -------------------------------------


class LanguageFile(NamedTuple):
    """``rules/<language>.json``: what one language derives from the
    rule set.

    The language is the file's name, so no member restates it — a member
    that restated it could disagree with it. No member names a measure
    either, so a language supplies the value of a quantity the general
    layer fixed and cannot substitute a quantity of its own.

    ``required_rules`` and ``checked_rules`` are sets because their
    order carries nothing; a repeat in the file is rejected before the
    set is built.

    ``guideline_version`` is ``None`` when the file states no version.
    ``levels`` holds one level per checked rule, the default included.
    """

    paths: tuple[PathGlob, ...]
    required_rules: frozenset[SmellId]
    checked_rules: frozenset[SmellId]
    parameters: Mapping[SmellId, Mapping[ParameterName, int]]
    examples: Mapping[SmellId, tuple[ExamplePath, ...]]
    conventions: Mapping[ConventionName, ConventionStatement]
    guideline_version: GuidelineVersion | None
    levels: Mapping[SmellId, RuleLevel]


def reject_a_missing_language_field(document: Mapping[str, object]) -> None:
    """Reject a file that omits one of the six members.

    A file that omits one says less than it appears to: a reader cannot
    tell an empty ``checked_rules`` from an unstated one.
    """
    for name in LANGUAGE_FILE_KEYS:
        if name not in document:
            raise RegistryRejection(f"{name} is missing")


def globs_of(document: Mapping[str, object]) -> tuple[PathGlob, ...]:
    """The globs one language governs."""
    named = sequence_field_of(document, "paths")
    if not named:
        raise RegistryRejection(
            "paths must name at least one glob; a language file that matches"
            " no file governs nothing"
        )
    reject_a_repeat(named, "paths")
    return tuple(PathGlob(value) for value in named)


def reject_a_rule_that_is_not_active(
    value: str, general: GeneralLayer
) -> None:
    """Reject an adopted ID the general layer does not state, or has
    retired."""
    entry = general.smells.get(SmellId(value))
    if entry is None:
        raise RegistryRejection(
            f"required_rules names {value};"
            " the general layer holds no such smell"
        )
    if isinstance(entry, RetiredSmell):
        raise RegistryRejection(
            f"required_rules names {value};"
            " a retired rule is enforced by nothing"
        )


def required_rules_of(
    document: Mapping[str, object], general: GeneralLayer
) -> frozenset[SmellId]:
    """This language's rule set: what a reader must satisfy, tool or no
    tool."""
    named = sequence_field_of(document, "required_rules")
    if not named:
        raise RegistryRejection(
            "required_rules must name at least one rule;"
            " a language that adopts"
            " nothing is governed by nothing"
        )
    reject_a_repeat(named, "required_rules")
    for value in named:
        reject_a_rule_that_is_not_active(value, general)
    return frozenset(smell_id_of(value) for value in named)


@deal.ensure(lambda _: _.result <= _.required_rules)
def checked_rules_of(
    document: Mapping[str, object],
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> frozenset[SmellId]:
    """The subset this language's checker reports.

    It is a declaration: a test compares it against the IDs the package
    can emit, so a detector reporting an undeclared ID fails the build
    rather than shipping a report the documents never mention. It may be
    empty, and a language with an empty one is governed by its rules all
    the same.
    """
    spelled = sequence_field_of(document, "checked_rules")
    reject_a_repeat(spelled, "checked_rules")
    for value in spelled:
        if SmellId(value) not in required_rules:
            raise RegistryRejection(
                f"checked_rules names {value}; required_rules does not"
            )
        reject_a_checked_rule_without_a_fix(SmellId(value), general)
    return frozenset(SmellId(value) for value in spelled)


def reject_a_checked_rule_without_a_fix(
    smell_id: SmellId, general: GeneralLayer
) -> None:
    """Reject a reported ID with no transformation.

    A report names the fix for each violation it lists by looking the ID
    up, so a checked ID with no transformation puts an empty fix
    reference in front of a user with no error.
    """
    entry = active_smells_of(general)[smell_id]
    if not entry.fix_ref:
        raise RegistryRejection(
            f"checked_rules names {smell_id}; the general layer states no"
            " fix_ref for it"
        )


# The fourth law of the derivation, stated where a positive threshold is
# established. On ``derived_rules_of`` the same law is a propagation law
# over a mapping a search cannot populate; here the value arrives as an
# argument, so a solver can put 0, a negative number or a boolean in
# front of it.
@deal.raises(RegistryRejection)
@deal.post(lambda result: result > 0)
def parameter_value_of(name: ParameterName, value: object) -> int:
    """One threshold a language states.

    A boolean is rejected on its own, before the integer test it would
    pass: ``True`` is an ``int`` in Python, so a boolean would silently
    mean 1.
    """
    if isinstance(value, bool):
        raise RegistryRejection(
            f"{name} must be a positive integer;"
            " a boolean would silently mean 1"
        )
    if not isinstance(value, int) or value < 1:
        raise RegistryRejection(
            f"{name} must be a positive integer; got {value!r}"
        )
    return value


def values_for_one_rule(
    smell_id: SmellId, stated: Mapping[str, object], quantity: MeasuredQuantity
) -> Mapping[ParameterName, int]:
    """Every value one rule's parameters take in one language.

    The names are exactly the ones the rule declares: an unknown name
    and a missing one are both rejected, because the rule's sentence
    reads each declared parameter once and a value for a parameter no
    sentence reads governs nothing.
    """
    for name in stated:
        if ParameterName(name) not in quantity.parameters:
            raise RegistryRejection(
                f"{smell_id} declares no parameter named {name}"
            )
    for declared in quantity.parameters:
        if declared not in stated:
            raise RegistryRejection(
                f"{smell_id} states no value for the declared"
                f" parameter {declared}"
            )
    return {
        parameter_name_of(name): parameter_value_of(
            parameter_name_of(name), value
        )
        for name, value in stated.items()
    }


def quantity_a_language_may_value(
    smell_id: SmellId,
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> MeasuredQuantity:
    """The quantity an ID must count for this language to state its
    value.

    A value for a rule the language does not adopt would govern nothing,
    and a value for a rule that counts nothing is compared against
    nothing.
    """
    if smell_id not in required_rules:
        raise RegistryRejection(
            f"parameters states a value for {smell_id}; required_rules does"
            " not name it"
        )
    quantity = quantity_of(general, smell_id)
    if quantity is None:
        raise RegistryRejection(
            f"parameters states a value for {smell_id}; it declares no measure"
        )
    return quantity


@deal.ensure(
    lambda _: (
        frozenset(_.result)
        == measured_rules_among(_.required_rules, _.general)
    )
)
@deal.ensure(
    lambda _: all(
        value > 0 for values in _.result.values() for value in values.values()
    )
)
def parameter_values_of(
    document: Mapping[str, object],
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> Mapping[SmellId, Mapping[ParameterName, int]]:
    """Every threshold this language states.

    Every adopted rule that counts a quantity states its value, whether
    a checker reports it or a reviewer applies it by reading the code:
    the rule's sentence reads the value as a placeholder, so a rule
    whose value no file supplies renders with a hole in it.
    """
    stated = mapping_field_of(document, "parameters")
    values = {
        smell_id_of(key): values_for_one_rule(
            smell_id_of(key),
            mapping_field_of(stated, key),
            quantity_a_language_may_value(
                smell_id_of(key), required_rules, general
            ),
        )
        for key in stated
    }
    for smell_id in measured_rules_among(required_rules, general):
        if smell_id not in values:
            raise RegistryRejection(
                f"parameters states no value for {smell_id}"
            )
    return values


VIOLATION_PREFIX = "violation_"
COMPLIANT_PREFIX = "compliant_"


def reject_an_example_outside_the_language(
    path: str, globs: Sequence[PathGlob]
) -> None:
    """Reject an example that is not a file of this language.

    Matching is glob matching over the path, so a brace alternation is
    not expanded: a language whose ``paths`` spells one matches no
    example.
    """
    for glob in globs:
        if Path(path).full_match(glob):
            return
    raise RegistryRejection("example path matches no glob in paths")


def reject_an_example_outside_the_repository(path: str) -> None:
    """Reject an example path that does not stay under the repository
    root.

    The path is joined to that root to be read, and joining discards the
    root for an absolute path, so an absolute or ``..``-bearing path
    would name a file the repository does not hold. The globs in
    ``paths`` do not stop one: ``**/*.py`` matches ``/etc/x.py`` as
    readily as ``examples/x.py``.

    The Windows flavour reads the candidate because it is the stricter
    of the two, and this verdict may not vary by host: it splits on both
    separators, so ``..\\outside\\x.py`` has a ``..`` part, and it
    recognises a drive or UNC anchor, so ``C:/x.py`` is anchored. The
    POSIX flavour sees one long filename in each and accepts it, while
    the join that follows uses the host's own flavour and lets both out
    of the repository on Windows.

    ``anchor`` rather than ``is_absolute()``: a rooted path carrying no
    drive, ``/etc/x.py``, is not absolute to Windows, and it discards
    the root it is joined to all the same.
    """
    candidate = PureWindowsPath(path)
    if candidate.anchor or ".." in candidate.parts:
        raise RegistryRejection("example path must be repository-relative")


def reject_an_incomplete_example_pair(
    smell_id: SmellId, paths: Sequence[ExamplePath]
) -> None:
    """Reject a checked rule whose examples assert only half of its
    verdict.

    A checked rule's examples are the files a test runs the checker over
    to assert the verdict, and one of the two alone does not assert it:
    a checker that reports the smell on every input passes a violation
    file, and one that reports nothing passes a compliant file.
    """
    names = [Path(path).name for path in paths]
    if not any(name.startswith(VIOLATION_PREFIX) for name in names):
        raise RegistryRejection(
            f"examples names no violation file for the checked {smell_id}"
        )
    if not any(name.startswith(COMPLIANT_PREFIX) for name in names):
        raise RegistryRejection(
            f"examples names no compliant file for the checked {smell_id}"
        )


def example_paths_of(
    smell_id: SmellId, named: Sequence[str], globs: Sequence[PathGlob]
) -> tuple[ExamplePath, ...]:
    """The files one rule is learned from, or asserted against."""
    if not named:
        raise RegistryRejection(
            f"examples states an empty array for {smell_id}"
        )
    reject_a_repeat(named, f"examples for {smell_id}")
    for path in named:
        reject_an_example_outside_the_repository(path)
        reject_an_example_outside_the_language(path, globs)
    return tuple(ExamplePath(path) for path in named)


def examples_of(
    document: Mapping[str, object],
    required_rules: frozenset[SmellId],
    checked_rules: frozenset[SmellId],
    globs: Sequence[PathGlob],
) -> Mapping[SmellId, tuple[ExamplePath, ...]]:
    """Every example this language names, per rule."""
    stated = mapping_field_of(document, "examples")
    examples = {
        smell_id_of(key): example_paths_of(
            smell_id_of(key), sequence_field_of(stated, key), globs
        )
        for key in stated
    }
    for smell_id in examples:
        if smell_id not in required_rules:
            raise RegistryRejection(
                f"examples names {smell_id}; required_rules does not"
            )
    for smell_id in checked_rules:
        if smell_id not in examples:
            raise RegistryRejection(f"examples names no file for {smell_id}")
        reject_an_incomplete_example_pair(smell_id, examples[smell_id])
    return examples


def conventions_of(
    document: Mapping[str, object],
) -> Mapping[ConventionName, ConventionStatement]:
    """The language's rules that carry no smell ID — line length, import
    form.

    A statement names no smell ID: a rule with an ID belongs to the
    general layer, and stating it here as well makes one rule two. A
    number is permitted, because a convention is language-specific and
    has no general layer to hold its unit.
    """
    stated = mapping_field_of(document, "conventions")
    return {
        convention_name_of(name): convention_statement_of(statement)
        for name, statement in stated.items()
    }


def convention_name_of(name: str) -> ConventionName:
    """The name one convention is listed under."""
    if not name:
        raise RegistryRejection("convention name must not be empty")
    return ConventionName(name)


def convention_statement_of(statement: object) -> ConventionStatement:
    """What one convention requires."""
    if not isinstance(statement, str) or not statement:
        raise RegistryRejection("convention statement must not be empty")
    prose = prose_of(statement)
    if SMELL_ID_PATTERN.search(prose) is not None:
        raise RegistryRejection(
            "a convention must name no smell ID; a rule with an ID lives in"
            " the general layer"
        )
    reject_emphasis_in_a_sentence(prose, "convention statement")
    return ConventionStatement(statement)


def guideline_version_of(
    document: Mapping[str, object],
) -> GuidelineVersion | None:
    """The guideline version a file states, or ``None`` when it states
    none.

    Its format is not checked: the version is compared with the
    checker's by exact match, so a typo fails that comparison.

    >>> guideline_version_of({"guideline_version": "10.1.0"})
    '10.1.0'
    """
    if GUIDELINE_VERSION_KEY not in document:
        return None
    stated = document[GUIDELINE_VERSION_KEY]
    if not isinstance(stated, str):
        raise RegistryRejection(f"{GUIDELINE_VERSION_KEY} must be a string")
    if not stated:
        raise RegistryRejection(f"{GUIDELINE_VERSION_KEY} must not be empty")
    return GuidelineVersion(stated)


def level_of(smell_id: SmellId, value: object) -> RuleLevel:
    """The level a file gives one checked rule.

    >>> level_of(SmellId("SMELL-H1"), "warn")
    <RuleLevel.WARN: 'warn'>
    """
    accepted = [level.value for level in RuleLevel]
    if isinstance(value, str) and value in accepted:
        return RuleLevel(value)
    quoted = [f'"{name}"' for name in accepted]
    raise RegistryRejection(
        f"levels gives {smell_id} the level {json.dumps(value)};"
        f" a level is {', '.join(quoted[:-1])} or {quoted[-1]}"
    )


@deal.ensure(lambda _: frozenset(_.result) == _.checked_rules)
def levels_of(
    document: Mapping[str, object], checked_rules: frozenset[SmellId]
) -> Mapping[SmellId, RuleLevel]:
    """The level of every checked rule.

    A level belongs to a checked rule only: a rule no checker reports
    has no run to fail. A checked rule the file does not name gets
    ``DEFAULT_RULE_LEVEL``.
    """
    stated: Mapping[str, object] = {}
    if LEVELS_KEY in document:
        stated = mapping_field_of(document, LEVELS_KEY)
    for key in stated:
        if SmellId(key) not in checked_rules:
            raise RegistryRejection(
                f"levels names {key}; checked_rules does not"
            )
    return {
        smell_id: level_of(
            smell_id, stated.get(smell_id, DEFAULT_RULE_LEVEL.value)
        )
        for smell_id in sorted(checked_rules)
    }


def language_file_of(
    document: Mapping[str, object], general: GeneralLayer
) -> LanguageFile:
    """The derivation a candidate language file states."""
    reject_a_missing_language_field(document)
    reject_an_unrecognised_field(
        document, LANGUAGE_FILE_KEYS + OPTIONAL_LANGUAGE_FILE_KEYS
    )
    globs = globs_of(document)
    required_rules = required_rules_of(document, general)
    checked_rules = checked_rules_of(document, required_rules, general)
    return LanguageFile(
        globs,
        required_rules,
        checked_rules,
        parameter_values_of(document, required_rules, general),
        examples_of(document, required_rules, checked_rules, globs),
        conventions_of(document),
        guideline_version_of(document),
        levels_of(document, checked_rules),
    )


# --- Across every language --------------------------------------------


def reject_an_unadopted_smell(
    general: GeneralLayer, languages: Iterable[LanguageFile]
) -> None:
    """Reject an active rule no language adopts.

    Because the reference runs one way, an unadopted rule is invisible
    from the general layer alone — nothing in that file says which
    languages exist — so this is the check that keeps a rule from being
    stated, rendered into the shared checklist, and enforced nowhere.
    """
    adopted: frozenset[SmellId] = frozenset()
    for language in languages:
        adopted = adopted | language.required_rules
    for smell_id in active_smells_of(general):
        if smell_id not in adopted:
            raise RegistryRejection(
                f"{smell_id} is active and no language adopts it"
            )


def reject_a_sentence_naming_a_language(
    general: GeneralLayer, language_names: Iterable[str]
) -> None:
    """Reject a name, rule or fix naming a language the registry holds.

    The languages that adopt a rule are the languages whose files name
    it, and a name, rule or fix naming one can disagree with them. The
    check needs the set of languages, so it belongs here rather than to
    a single entry: which names are forbidden is not a property of the
    entry alone."""
    names = tuple(language_names)
    for entry in active_smells_of(general).values():
        reject_one_sentence_naming_a_language(entry, names)


def reject_one_sentence_naming_a_language(
    entry: ActiveSmell, language_names: Sequence[str]
) -> None:
    """Reject one entry's name, rule or fix naming a language.

    The fix and the name are held to it as well: every language's
    document renders the fix and links the name's heading, so either one
    naming one language is false in the documents of the others."""
    sentences = (
        ("name", entry.name),
        ("rule", entry.rule),
        ("fix", entry.fix),
    )
    named = [
        (field_name, name)
        for field_name, sentence in sentences
        for name in language_names
        if name.casefold() in prose_of(sentence).casefold()
    ]
    if named:
        field_name, name = named[0]
        raise RegistryRejection(
            f"{entry.smell_id}'s {field_name} names the language {name}; the"
            " languages that adopt it are the ones whose files name it"
        )


def reject_an_absent_example(
    language: LanguageFile, repository_root: Path
) -> None:
    """Reject an example path naming no file.

    This is the one check that reads the filesystem, so it is separate:
    a loader stays pure, and a checker installed from a package has no
    ``examples/`` directory to look in.
    """
    for path in every_example_path(language):
        if not (repository_root / path).is_file():
            raise RegistryRejection("example path names no file")


def every_example_path(language: LanguageFile) -> tuple[ExamplePath, ...]:
    """Every example path the language names, across every rule."""
    return tuple(
        path for paths in language.examples.values() for path in paths
    )


# --- The derived rule -------------------------------------------------


class DerivedRule(NamedTuple):
    """One rule as one language enforces it: its rule and fix, rendered.

    This is what a generated rule document and a report read.
    ``sentence`` is the rule and ``fix`` the fix, and both carry the
    language's numbers, so nothing downstream substitutes anything.
    ``enforcement`` says whether a tool or a reviewer reports a
    violation."""

    smell_id: SmellId
    severity: Severity
    sentence: str
    values: Mapping[ParameterName, int]
    fix: str
    fix_ref: tuple[TransformationId, ...]
    enforcement: Enforcement


# The second law of the derivation, stated where the substituting
# happens. The sentence arrives as a plain ``str`` rather than a
# ``RuleSentence`` because a counterexample to this law is a sentence
# that still holds a placeholder, and CrossHair gives a subclass of
# ``str`` no symbolic content — so on the ``RuleSentence`` spelling the
# search finds nothing to report. The argument is read as text here and
# nothing uses where the text came from.
@deal.ensure(
    lambda _: all(f"{{{name}}}" not in _.result for name in _["values"])
)
def sentence_with_values(
    sentence: str, values: Mapping[ParameterName, int]
) -> str:
    """The rule sentence with each stated value substituted for its
    placeholder.

    >>> text = "A function takes more than {limit} parameters."
    >>> sentence = RuleSentence(text)
    >>> sentence_with_values(sentence, {ParameterName("limit"): 5})
    'A function takes more than 5 parameters.'
    """
    rendered = str(sentence)
    for name, value in values.items():
        rendered = rendered.replace(f"{{{name}}}", str(value))
    return rendered


# The third law of the derivation, stated where one rule's reporter is
# decided. On ``derived_rules_of`` the same law speaks about the record
# set, and reaching it there means building a record; here both
# arguments are the search's to choose.
@deal.ensure(
    lambda _: (_.result == "checker") == (_.smell_id in _.checked_rules)
)
def enforcement_of(
    smell_id: SmellId, checked_rules: frozenset[SmellId]
) -> Enforcement:
    """Who reports a violation of this rule in this language."""
    if smell_id in checked_rules:
        return "checker"
    return "reviewer"


# The first law of the derivation, stated over the IDs the records are
# built from. On ``derived_rules_of`` the same law speaks about the
# records, and a record carries a severity read from its ID, which no ID
# a search builds carries — so the law holds there over an empty record
# set and says nothing. Over the IDs alone there is nothing to read, and
# the law is searched.
@deal.ensure(lambda _: frozenset(_.result) == _.required_rules)
@deal.ensure(lambda _: list(_.result) == sorted(_.result))
def adopted_ids_in_order(
    required_rules: frozenset[SmellId],
) -> tuple[SmellId, ...]:
    """Every rule the language adopts, ordered so two renderings agree.

    >>> adopted = frozenset({SmellId("SMELL-M6"), SmellId("SMELL-C4")})
    >>> adopted_ids_in_order(adopted)
    ('SMELL-C4', 'SMELL-M6')
    """
    return tuple(sorted(required_rules))


# A ``LanguageFile`` built by ``language_file_of`` satisfies all three
# of these by construction. They are stated anyway, because the type
# does not say that a value was built by its constructor, and the last
# law below is a propagation law: it holds only of values that arrive
# positive.
#
# The first precondition prevents an adopted ID absent from the general
# layer from reaching a bare ``KeyError`` during lookup.
@deal.raises(RegistryRejection)
@deal.pre(
    lambda general, language: (
        language.required_rules <= frozenset(active_smells_of(general))
    )
)
@deal.pre(
    lambda general, language: language.checked_rules <= language.required_rules
)
@deal.pre(
    lambda general, language: all(
        threshold > 0
        for thresholds in language.parameters.values()
        for threshold in thresholds.values()
    )
)
@deal.ensure(
    lambda _: (
        frozenset(rule.smell_id for rule in _.result)
        == _.language.required_rules
    )
)
@deal.ensure(
    lambda _: all(
        f"{{{name}}}" not in rendered
        for rule in _.result
        for rendered in (rule.sentence, rule.fix)
        for name in rule.values
    )
)
@deal.ensure(
    lambda _: (
        frozenset(
            rule.smell_id for rule in _.result if rule.enforcement == "checker"
        )
        == _.language.checked_rules
    )
)
@deal.ensure(
    lambda _: all(
        value > 0 for rule in _.result for value in rule.values.values()
    )
)
def derived_rules_of(
    general: GeneralLayer, language: LanguageFile
) -> tuple[DerivedRule, ...]:
    """Every rule this language is governed by, as the language states
    it.

    One record per adopted rule, ordered by ID so two renderings of one
    language list the rules in the same order.
    """
    return tuple(
        derived_rule_of(active_smells_of(general)[smell_id], language)
        for smell_id in adopted_ids_in_order(language.required_rules)
    )


def derived_rule_of(entry: ActiveSmell, language: LanguageFile) -> DerivedRule:
    """One rule as one language enforces it."""
    values = language.parameters.get(entry.smell_id, {})
    return DerivedRule(
        entry.smell_id,
        severity_of(entry.smell_id),
        sentence_with_values(entry.rule, values),
        values,
        sentence_with_values(entry.fix, values),
        entry.fix_ref,
        enforcement_of(entry.smell_id, language.checked_rules),
    )
