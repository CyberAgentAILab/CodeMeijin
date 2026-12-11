"""The language layer of the rule registry, and the rules it derives.

A file ``rules/<language>.json`` states which rules of the general layer
one language adopts, which of them its checker reports, and the number
each parameterized rule takes in that language. This module turns the
text of such a file into a ``LanguageFile``, or raises ``ValueError``
naming the file, and combines it with the general layer into the rules
the language enforces. It reads no file itself: text in, a record or an
error out.

``spec/rule_registry.py`` is the normative schema this loader
implements, and where the two disagree the schema is right.
``tests/python_quality_analysis/test_language_derivation_differential.py``
holds this module to the schema, and
``spec/registry_validation_cases/language_file_cases.json`` states the
wording of every rejection.

Two checks need more than one file's text, so they are separate
functions: ``reject_an_absent_example`` reads the filesystem, and
``reject_an_unadopted_smell`` reads every language file at once. A
checker installed from a package has no ``examples/`` directory and
loads one language, so only this repository's own tests call them.

The contracts are ``assert`` statements, for the reason
``python_quality_analysis.rule_registry`` gives.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum
from pathlib import Path, PureWindowsPath
from typing import Literal, NamedTuple

from python_quality_analysis.rule_registry import (
    SMELL_ID_PATTERN,
    ActiveSmell,
    GeneralLayer,
    MeasuredQuantity,
    ParameterName,
    RegistryRejection,
    RetiredSmell,
    Severity,
    SmellId,
    TransformationId,
    document_of,
    matched_text,
    object_field,
    prose_of,
    reject_a_repeat,
    reject_emphasis,
    reject_unknown_fields,
    severity_of,
    string_array_field,
)

# --- Identifiers ------------------------------------------------------
#
# Distinct subclasses of ``str``, as in ``rule_registry``.


class PathGlob(str):
    """One glob a language file claims files under."""


class ExamplePath(str):
    """A path to one violating or compliant example file."""


class ConventionName(str):
    """The name of one convention a language file states."""


class ConventionStatement(str):
    """What one convention requires."""


class GuidelineVersion(str):
    """The guideline release one language file is written for."""


Enforcement = Literal["checker", "reviewer"]


class RuleLevel(StrEnum):
    """What a violation of one checked rule does to a checker run.

    ``error`` is reported and fails the run, ``warn`` is reported and
    does not fail it, and ``off`` is not reported.
    """

    ERROR = "error"
    WARN = "warn"
    OFF = "off"


CHECKER: Enforcement = "checker"
REVIEWER: Enforcement = "reviewer"

LANGUAGE_FILE_KEYS = (
    "paths",
    "required_rules",
    "checked_rules",
    "parameters",
    "examples",
    "conventions",
)
# A member a file may leave out. The loader returns its value and
# compares nothing: whether it must match the checker depends on where
# the file came from, which the loader does not know.
GUIDELINE_VERSION_KEY = "guideline_version"
# A file that leaves this member out, or a checked rule it does not
# name, gets DEFAULT_RULE_LEVEL, so a copy of a language file written
# before levels existed keeps failing on every checked rule.
LEVELS_KEY = "levels"
DEFAULT_RULE_LEVEL = RuleLevel.ERROR
OPTIONAL_LANGUAGE_FILE_KEYS = (GUIDELINE_VERSION_KEY, LEVELS_KEY)

# A checked rule's examples are the files a test runs the checker over,
# so the pair is told apart by the prefix of the file name.
VIOLATION_PREFIX = "violation_"
COMPLIANT_PREFIX = "compliant_"


# --- Records ----------------------------------------------------------


class LanguageFile(NamedTuple):
    """``rules/<language>.json``: what one language derives from the
    rules.

    The language is the file's name, so no member restates it. No member
    names a measure: a language supplies the value of a quantity the
    general layer fixed and cannot substitute a quantity of its own.
    """

    paths: tuple[PathGlob, ...]
    required_rules: frozenset[SmellId]
    checked_rules: frozenset[SmellId]
    parameters: Mapping[SmellId, Mapping[ParameterName, int]]
    examples: Mapping[SmellId, tuple[ExamplePath, ...]]
    conventions: Mapping[ConventionName, ConventionStatement]
    guideline_version: GuidelineVersion | None
    levels: Mapping[SmellId, RuleLevel]


class DerivedRule(NamedTuple):
    """One rule as one language enforces it: the sentences, rendered.

    The rule and fix sentences carry the language's numbers, so nothing
    downstream substitutes anything, and ``enforcement`` says whether a
    tool or a reviewer reports a violation.
    """

    smell_id: SmellId
    severity: Severity
    sentence: str
    values: Mapping[ParameterName, int]
    fix: str
    fix_ref: tuple[TransformationId, ...]
    enforcement: Enforcement


# --- Reading the general layer ----------------------------------------


def active_smells_of(general: GeneralLayer) -> Mapping[SmellId, ActiveSmell]:
    """Return every smell the guideline asserts, leaving out retired
    ones.

    Example:
        >>> active_smells_of(GeneralLayer({}, {}))
        {}
    """
    return {
        smell_id: entry
        for smell_id, entry in general.smells.items()
        if isinstance(entry, ActiveSmell)
    }


def quantity_of(
    general: GeneralLayer, smell_id: SmellId
) -> MeasuredQuantity | None:
    """Return what one active rule counts, or ``None`` if it counts
    nothing.

    An ID the general layer does not hold as active counts nothing too.
    """
    entry = active_smells_of(general).get(smell_id)
    if entry is None:
        return None
    return entry.quantity


def measured_rules_among(
    smell_ids: frozenset[SmellId], general: GeneralLayer
) -> frozenset[SmellId]:
    """Return those of the IDs whose rule counts a quantity, so needs a
    value.

    Example:
        >>> measured_rules_among(frozenset(), GeneralLayer({}, {}))
        frozenset()
    """
    return frozenset(
        smell_id
        for smell_id in smell_ids
        if quantity_of(general, smell_id) is not None
    )


# --- The rule sets ----------------------------------------------------


def globs_of(document: Mapping[str, object]) -> tuple[PathGlob, ...]:
    """Return the globs one language governs.

    Example:
        >>> globs_of({"paths": []})
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
paths must name at least one glob; a language file that matches no \
file governs nothing
    """
    named = string_array_field(document, "paths")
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
    """Reject an adopted ID the general layer does not state, or
    retired."""
    entry = general.smells.get(SmellId(value))
    if entry is None:
        raise RegistryRejection(
            f"required_rules names {value}; the general layer holds no such"
            " smell"
        )
    if isinstance(entry, RetiredSmell):
        raise RegistryRejection(
            f"required_rules names {value}; a retired rule is enforced by"
            " nothing"
        )


def required_rules_of(
    document: Mapping[str, object], general: GeneralLayer
) -> frozenset[SmellId]:
    """Return what a reader must satisfy in this language, tool or no
    tool.

    Example:
        >>> empty = GeneralLayer({}, {})
        >>> required_rules_of({"required_rules": []}, empty)
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
required_rules must name at least one rule; a language that adopts \
nothing is governed by nothing
    """
    named = string_array_field(document, "required_rules")
    if not named:
        raise RegistryRejection(
            "required_rules must name at least one rule; a language that"
            " adopts nothing is governed by nothing"
        )
    reject_a_repeat(named, "required_rules")
    for value in named:
        reject_a_rule_that_is_not_active(value, general)
    return frozenset(SmellId(value) for value in named)


def reject_a_checked_rule_without_a_fix(
    smell_id: SmellId, general: GeneralLayer
) -> None:
    """Reject a reported ID that no transformation fixes.

    A report names the fix for each violation it lists by looking the ID
    up, so a checked ID with no transformation puts an empty fix
    reference in front of a user.
    """
    if not active_smells_of(general)[smell_id].fix_ref:
        raise RegistryRejection(
            f"checked_rules names {smell_id}; the general layer states no"
            " fix_ref for it"
        )


def checked_rules_of(
    document: Mapping[str, object],
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> frozenset[SmellId]:
    """Return the subset of the required rules this language's checker
    reports.

    It may be empty: a language with no checker is governed by its rules
    all the same.
    """
    spelled = string_array_field(document, "checked_rules")
    reject_a_repeat(spelled, "checked_rules")
    for value in spelled:
        if SmellId(value) not in required_rules:
            raise RegistryRejection(
                f"checked_rules names {value}; required_rules does not"
            )
        reject_a_checked_rule_without_a_fix(SmellId(value), general)
    checked = frozenset(SmellId(value) for value in spelled)
    assert checked <= required_rules
    return checked


# --- The parameters ---------------------------------------------------


def parameter_value_of(name: ParameterName, value: object) -> int:
    """Return one threshold a language states.

    A boolean is rejected on its own, before the integer test it would
    pass: ``True`` is an ``int`` in Python, so it would silently mean 1.

    Example:
        >>> parameter_value_of(ParameterName("limit"), 5)
        5
        >>> parameter_value_of(ParameterName("limit"), 0)
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
limit must be a positive integer; got 0
    """
    if isinstance(value, bool):
        raise RegistryRejection(
            f"{name} must be a positive integer; a boolean would silently"
            " mean 1"
        )
    if not isinstance(value, int) or value < 1:
        raise RegistryRejection(
            f"{name} must be a positive integer; got {value!r}"
        )
    assert value > 0
    return value


def values_for_one_rule(
    smell_id: SmellId,
    stated: Mapping[str, object],
    quantity: MeasuredQuantity,
) -> Mapping[ParameterName, int]:
    """Return every value one rule's parameters take in one language.

    The names are exactly the ones the rule declares, because the rule's
    sentence reads each declared parameter once.
    """
    for name in stated:
        if ParameterName(name) not in quantity.parameters:
            raise RegistryRejection(
                f"{smell_id} declares no parameter named {name}"
            )
    for declared in quantity.parameters:
        if declared not in stated:
            raise RegistryRejection(
                f"{smell_id} states no value for the declared parameter"
                f" {declared}"
            )
    return {
        ParameterName(name): parameter_value_of(ParameterName(name), value)
        for name, value in stated.items()
    }


def quantity_a_language_may_value(
    smell_id: SmellId,
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> MeasuredQuantity:
    """Return the quantity an ID counts, when this language may value
    it.

    A value for a rule the language does not adopt governs nothing, and
    a value for a rule that counts nothing is compared against nothing.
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


def smell_key_of(key: str) -> SmellId:
    """Return the smell ID a key of a language file's object names.

    Example:
        >>> smell_key_of("SMELL-H1")
        'SMELL-H1'
    """
    return SmellId(
        matched_text(
            key, SMELL_ID_PATTERN, "smell key does not match SMELL-[CHM][0-9]+"
        )
    )


def reject_a_measured_rule_without_values(
    values: Mapping[SmellId, object],
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> None:
    """Reject an adopted rule that counts a quantity and states no
    value.

    A checker and a reviewer both need the number: the rule's sentence
    reads it as a placeholder, so a rule no file values renders with a
    hole.
    """
    for smell_id in sorted(measured_rules_among(required_rules, general)):
        if smell_id not in values:
            raise RegistryRejection(
                f"parameters states no value for {smell_id}"
            )


def parameter_values_of(
    document: Mapping[str, object],
    required_rules: frozenset[SmellId],
    general: GeneralLayer,
) -> Mapping[SmellId, Mapping[ParameterName, int]]:
    """Return every threshold this language states, per rule."""
    stated = object_field(document, "parameters")
    values = {
        smell_key_of(key): values_for_one_rule(
            smell_key_of(key),
            object_field(stated, key),
            quantity_a_language_may_value(
                smell_key_of(key), required_rules, general
            ),
        )
        for key in stated
    }
    reject_a_measured_rule_without_values(values, required_rules, general)
    assert frozenset(values) == measured_rules_among(required_rules, general)
    return values


# --- The examples -----------------------------------------------------


def reject_an_example_outside_the_repository(path: str) -> None:
    """Reject an example path that does not stay under the repository
    root.

    Joining a root to an absolute path discards the root, so an absolute
    or ``..``-bearing path names a file the repository does not hold.
    The Windows flavour reads the path because it is the stricter one
    and the verdict may not vary by host: it splits on both separators
    and knows a drive, a UNC share and a rooted path as anchors.

    Example:
        >>> reject_an_example_outside_the_repository("../outside.py")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
example path must be repository-relative
    """
    candidate = PureWindowsPath(path)
    if candidate.anchor or ".." in candidate.parts:
        raise RegistryRejection("example path must be repository-relative")


def reject_an_example_outside_the_language(
    path: str, globs: Sequence[PathGlob]
) -> None:
    """Reject an example that is not a file of this language.

    Matching is glob matching over the path, so a brace alternation is
    not expanded: a language whose ``paths`` spells one matches no
    example.
    """
    if not any(Path(path).full_match(glob) for glob in globs):
        raise RegistryRejection("example path matches no glob in paths")


def example_paths_of(
    smell_id: SmellId, named: Sequence[str], globs: Sequence[PathGlob]
) -> tuple[ExamplePath, ...]:
    """Return the files one rule is learned from, or asserted
    against."""
    if not named:
        raise RegistryRejection(
            f"examples states an empty array for {smell_id}"
        )
    reject_a_repeat(named, f"examples for {smell_id}")
    for path in named:
        reject_an_example_outside_the_repository(path)
        reject_an_example_outside_the_language(path, globs)
    return tuple(ExamplePath(path) for path in named)


def reject_an_incomplete_example_pair(
    smell_id: SmellId, paths: Sequence[ExamplePath]
) -> None:
    """Reject a checked rule whose examples assert only half of its
    verdict.

    A checker that reports the smell on every input passes a violation
    file, and one that reports nothing passes a compliant file, so a
    checked rule names one of each.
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


def reject_examples_outside_the_rule_sets(
    examples: Mapping[SmellId, tuple[ExamplePath, ...]],
    required_rules: frozenset[SmellId],
    checked_rules: frozenset[SmellId],
) -> None:
    """Reject examples for an unadopted rule, and a checked rule
    without."""
    for smell_id in examples:
        if smell_id not in required_rules:
            raise RegistryRejection(
                f"examples names {smell_id}; required_rules does not"
            )
    for checked_id in sorted(checked_rules):
        if checked_id not in examples:
            raise RegistryRejection(f"examples names no file for {checked_id}")
        reject_an_incomplete_example_pair(checked_id, examples[checked_id])


def examples_of(
    document: Mapping[str, object],
    required_rules: frozenset[SmellId],
    checked_rules: frozenset[SmellId],
    globs: Sequence[PathGlob],
) -> Mapping[SmellId, tuple[ExamplePath, ...]]:
    """Return every example this language names, per rule."""
    stated = object_field(document, "examples")
    examples = {
        smell_key_of(key): example_paths_of(
            smell_key_of(key), string_array_field(stated, key), globs
        )
        for key in stated
    }
    reject_examples_outside_the_rule_sets(
        examples, required_rules, checked_rules
    )
    return examples


# --- The conventions --------------------------------------------------


def convention_name_of(name: str) -> ConventionName:
    """Return the name one convention is listed under."""
    if not name:
        raise RegistryRejection("convention name must not be empty")
    return ConventionName(name)


def convention_statement_of(statement: object) -> ConventionStatement:
    """Return what one convention requires.

    A statement names no smell ID: a rule with an ID belongs to the
    general layer. A number is permitted, because a convention has no
    general layer to hold its unit.

    Example:
        >>> convention_statement_of("at most 79 characters (PEP 8)")
        'at most 79 characters (PEP 8)'
    """
    if not isinstance(statement, str) or not statement:
        raise RegistryRejection("convention statement must not be empty")
    prose = prose_of(statement)
    if SMELL_ID_PATTERN.search(prose) is not None:
        raise RegistryRejection(
            "a convention must name no smell ID; a rule with an ID lives in"
            " the general layer"
        )
    reject_emphasis(prose, "convention statement")
    return ConventionStatement(statement)


def conventions_of(
    document: Mapping[str, object],
) -> Mapping[ConventionName, ConventionStatement]:
    """Return the language's rules that carry no smell ID."""
    stated = object_field(document, "conventions")
    return {
        convention_name_of(name): convention_statement_of(statement)
        for name, statement in stated.items()
    }


# --- The guideline version --------------------------------------------


def guideline_version_of(
    document: Mapping[str, object],
) -> GuidelineVersion | None:
    """Return the guideline version a file states, or ``None`` when it
    states none.

    Its format is not checked: the version is compared with the
    checker's by exact match, so a typo fails that comparison.

    Example:
        >>> guideline_version_of({"guideline_version": "10.1.0"})
        '10.1.0'
        >>> guideline_version_of({}) is None
        True
    """
    if GUIDELINE_VERSION_KEY not in document:
        return None
    stated = document[GUIDELINE_VERSION_KEY]
    if not isinstance(stated, str):
        raise RegistryRejection(f"{GUIDELINE_VERSION_KEY} must be a string")
    if not stated:
        raise RegistryRejection(f"{GUIDELINE_VERSION_KEY} must not be empty")
    return GuidelineVersion(stated)


# --- The levels -------------------------------------------------------


def level_of(smell_id: SmellId, value: object) -> RuleLevel:
    """Return the level a file gives one checked rule, or raise naming
    the value.

    Examples:
        >>> level_of(SmellId("SMELL-H1"), "warn")
        <RuleLevel.WARN: 'warn'>
        >>> level_of(SmellId("SMELL-H1"), "warning")
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
levels gives SMELL-H1 the level "warning"; a level is "error", \
"warn" or "off"
    """
    accepted = [level.value for level in RuleLevel]
    if isinstance(value, str) and value in accepted:
        return RuleLevel(value)
    quoted = [f'"{name}"' for name in accepted]
    raise RegistryRejection(
        f"levels gives {smell_id} the level {json.dumps(value)};"
        f" a level is {', '.join(quoted[:-1])} or {quoted[-1]}"
    )


def levels_of(
    document: Mapping[str, object], checked_rules: frozenset[SmellId]
) -> Mapping[SmellId, RuleLevel]:
    """Return the level of every checked rule.

    A level belongs to a checked rule only: a rule no checker reports
    has no run to fail. A checked rule the file does not name gets
    ``DEFAULT_RULE_LEVEL``.

    Example:
        >>> checked = frozenset(
        ...     {SmellId("SMELL-C1"), SmellId("SMELL-H1")})
        >>> levels = levels_of(
        ...     {"levels": {"SMELL-H1": "warn"}}, checked)
        >>> [str(levels[smell_id]) for smell_id in sorted(checked)]
        ['error', 'warn']
    """
    stated: Mapping[str, object] = {}
    if LEVELS_KEY in document:
        stated = object_field(document, LEVELS_KEY)
    for key in stated:
        if SmellId(key) not in checked_rules:
            raise RegistryRejection(
                f"levels names {key}; checked_rules does not"
            )
    levels = {
        smell_id: level_of(
            smell_id, stated.get(smell_id, DEFAULT_RULE_LEVEL.value)
        )
        for smell_id in sorted(checked_rules)
    }
    assert frozenset(levels) == checked_rules
    return levels


# --- One language file ------------------------------------------------


def reject_a_missing_language_field(document: Mapping[str, object]) -> None:
    """Reject a file that omits one of the six members.

    A reader cannot tell an empty ``checked_rules`` from an unstated
    one.
    """
    missing = [name for name in LANGUAGE_FILE_KEYS if name not in document]
    if missing:
        raise RegistryRejection(f"{missing[0]} is missing")


def language_file_of(
    document: Mapping[str, object], general: GeneralLayer
) -> LanguageFile:
    """Return the language file a parsed document states, or raise.

    Example:
        >>> general = GeneralLayer({}, {})
        >>> language_file_of({"paths": ["**/*.py"]}, general)
        Traceback (most recent call last):
        python_quality_analysis.rule_registry.RegistryRejection: \
required_rules is missing
    """
    reject_a_missing_language_field(document)
    reject_unknown_fields(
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


def language_file_from_json_text(
    text: str, source: str, general: GeneralLayer
) -> LanguageFile:
    """Return the language file JSON text states, or raise naming the
    source.

    Public because it is the pure part of loading: nothing here reads a
    file, so a caller decides where the text comes from. The general
    layer is an argument because half the checks compare the two layers.

    Example:
        >>> general = GeneralLayer({}, {})
        >>> language_file_from_json_text("[]", "a.json", general)
        Traceback (most recent call last):
        ValueError: a.json: expected a JSON object, got an array
    """
    try:
        return language_file_of(document_of(text), general)
    except RegistryRejection as rejection:
        raise ValueError(f"{source}: {rejection}") from None


def guideline_version_from_json_text(
    text: str, source: str
) -> GuidelineVersion | None:
    """Return the guideline version JSON text states, or raise naming
    the source.

    Read apart from the rest of the file so that a run can compare the
    version before it checks the file against the current registry: a
    file written for another guideline can fail that check, and only
    the version tells its author how to fix it.

    Example:
        >>> guideline_version_from_json_text(
        ...     '{"guideline_version": "10.1.0", "old": 1}', "a.json")
        '10.1.0'
        >>> guideline_version_from_json_text('{"guideline_version": 1}',
        ...     "a.json")
        Traceback (most recent call last):
        ValueError: a.json: guideline_version must be a string
    """
    try:
        return guideline_version_of(document_of(text))
    except RegistryRejection as rejection:
        raise ValueError(f"{source}: {rejection}") from None


# --- Checks that read more than one file's text -----------------------


def reject_an_absent_example(
    language: LanguageFile, repository_root: Path, source: str
) -> None:
    """Reject an example path naming no file, naming the source.

    Example:
        >>> language = LanguageFile(
        ...     (), frozenset(), frozenset(), {}, {}, {}, None, {})
        >>> reject_an_absent_example(language, Path("."), "a.json")
    """
    paths = [path for paths in language.examples.values() for path in paths]
    if not all((repository_root / path).is_file() for path in paths):
        raise ValueError(f"{source}: example path names no file")


def reject_an_unadopted_smell(
    general: GeneralLayer, languages: Iterable[LanguageFile], source: str
) -> None:
    """Reject an active rule no language adopts, naming the source.

    The reference runs one way, from a language to a rule, so an
    unadopted rule is invisible from the general layer alone: nothing in
    that file says which languages exist.

    Example:
        >>> general = GeneralLayer({}, {})
        >>> reject_an_unadopted_smell(general, [], "a.json")
    """
    adopted = frozenset().union(
        *(language.required_rules for language in languages)
    )
    unadopted = [
        smell_id
        for smell_id in active_smells_of(general)
        if smell_id not in adopted
    ]
    if unadopted:
        raise ValueError(
            f"{source}: {unadopted[0]} is active and no language adopts it"
        )


# --- The derived rules ------------------------------------------------


def sentence_with_values(
    sentence: str, values: Mapping[ParameterName, int]
) -> str:
    """Return the rule sentence with each value in place of its
    placeholder.

    Example:
        >>> sentence_with_values(
        ...     "A function takes more than {limit} parameters.",
        ...     {ParameterName("limit"): 5},
        ... )
        'A function takes more than 5 parameters.'
    """
    rendered = str(sentence)
    for name, value in values.items():
        rendered = rendered.replace(f"{{{name}}}", str(value))
    assert all(f"{{{name}}}" not in rendered for name in values)
    return rendered


def enforcement_of(
    smell_id: SmellId, checked_rules: frozenset[SmellId]
) -> Enforcement:
    """Return who reports a violation of this rule in this language.

    Example:
        >>> enforcement_of(SmellId("SMELL-M6"), frozenset())
        'reviewer'
    """
    if smell_id in checked_rules:
        return CHECKER
    return REVIEWER


def adopted_ids_in_order(
    required_rules: frozenset[SmellId],
) -> tuple[SmellId, ...]:
    """Return every rule the language adopts, ordered so renderings
    agree.

    Example:
        >>> adopted_ids_in_order(
        ...     frozenset({SmellId("SMELL-M6"), SmellId("SMELL-C4")})
        ... )
        ('SMELL-C4', 'SMELL-M6')
    """
    return tuple(sorted(required_rules))


def derived_rule_of(entry: ActiveSmell, language: LanguageFile) -> DerivedRule:
    """Return one rule as one language enforces it."""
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


def derived_rules_of(
    general: GeneralLayer, language: LanguageFile
) -> tuple[DerivedRule, ...]:
    """Return every rule this language is governed by, ordered by ID.

    The order is fixed so that two renderings of one language list the
    rules alike. A ``LanguageFile`` built by ``language_file_of`` meets
    the three preconditions by construction; they are stated because the
    type does not say a value came from that constructor.

    Example:
        >>> derived_rules_of(
        ...     GeneralLayer({}, {}),
        ...     LanguageFile(
        ...         (), frozenset(), frozenset(), {}, {}, {}, None, {}),
        ... )
        ()
    """
    active = active_smells_of(general)
    assert language.required_rules <= frozenset(active)
    assert language.checked_rules <= language.required_rules
    assert all(
        value > 0
        for values in language.parameters.values()
        for value in values.values()
    )
    rules = tuple(
        derived_rule_of(active[smell_id], language)
        for smell_id in adopted_ids_in_order(language.required_rules)
    )
    assert frozenset(rule.smell_id for rule in rules) == (
        language.required_rules
    )
    assert language.checked_rules == frozenset(
        rule.smell_id for rule in rules if rule.enforcement == CHECKER
    )
    return rules
