"""The rule thresholds and levels the checker enforces, read from a
language file.

A threshold decides a verdict, so it is part of the rule rather than of
the code: ``rules/python.json`` states each one beside the smell ID it
belongs to. A run reads exactly one language file — the shipped
``rules/python.json``, or the file ``--config`` names, which replaces it
whole. The shipped file is a source, not a fallback, so no number or
level of a run comes from anywhere else.
"""

from __future__ import annotations

from collections.abc import Mapping
from importlib.metadata import version
from pathlib import Path
from typing import NamedTuple

from python_quality_analysis.argument_rejection import (
    RejectedArgument,
    exit_on_a_rejected_argument,
)
from python_quality_analysis.guideline_version import (
    CHECKER_DISTRIBUTION,
    reject_a_guideline_version_mismatch,
)
from python_quality_analysis.language_derivation import (
    LanguageFile,
    RuleLevel,
    guideline_version_from_json_text,
    language_file_from_json_text,
)
from python_quality_analysis.registry_files import (
    PYTHON_LANGUAGE_FILE_NAME,
    shipped_file_source,
    shipped_general_layer,
    shipped_python_language_file,
)
from python_quality_analysis.rule_registry import (
    ActiveSmell,
    GeneralLayer,
    ParameterName,
    SmellId,
)


class RuleThresholds(NamedTuple):
    """Each number a detector compares a measure against.

    Every field is named after the registry parameter it holds, and
    the registry names the rule that declares it.
    """

    statement_limit: int
    chain_limit: int
    parameter_limit: int
    nesting_limit: int


def smell_of_each_parameter(
    general: GeneralLayer,
) -> dict[ParameterName, SmellId]:
    """Return the smell that declares each parameter of the registry.

    Example:
        >>> smells = smell_of_each_parameter(shipped_general_layer())
        >>> all(name in smells for name in RuleThresholds._fields)
        True
    """
    return {
        name: smell_id
        for smell_id, smell in general.smells.items()
        if isinstance(smell, ActiveSmell) and smell.quantity is not None
        for name in smell.quantity.parameters
    }


SMELL_OF_THRESHOLD = smell_of_each_parameter(shipped_general_layer())


def threshold_of(language: LanguageFile, name: str, source: str) -> int:
    """Return one threshold the language file states, or raise naming
    it.

    A language file has to state a value only for a rule it adopts, so a
    valid file can still lack a number the checker needs.

    Example:
        >>> language = LanguageFile(
        ...     (), frozenset(), frozenset(), {}, {}, {}, None, {})
        >>> threshold_of(language, "chain_limit", "a.json")
        Traceback (most recent call last):
        ValueError: a.json: the checker measures SMELL-C4, and the \
file states no chain_limit for it
    """
    smell_id = SMELL_OF_THRESHOLD[ParameterName(name)]
    values = language.parameters.get(smell_id, {})
    if ParameterName(name) not in values:
        raise ValueError(
            f"{source}: the checker measures {smell_id}, and the file states"
            f" no {name} for it"
        )
    return values[ParameterName(name)]


def rule_thresholds_of(language: LanguageFile, source: str) -> RuleThresholds:
    """Return every threshold the checker needs from one language file.

    Example:
        >>> from python_quality_analysis.registry_files import (
        ...     shipped_general_layer, shipped_python_language_file)
        >>> general = shipped_general_layer()
        >>> language = shipped_python_language_file(general)
        >>> path = "rules/python.json"
        >>> rule_thresholds_of(language, path).nesting_limit
        3
    """
    return RuleThresholds(
        *(
            threshold_of(language, name, source)
            for name in RuleThresholds._fields
        )
    )


class RuleSettings(NamedTuple):
    """What one language file decides about a run: the number each
    detector compares against, and the level of each checked rule."""

    thresholds: RuleThresholds
    levels: Mapping[SmellId, RuleLevel]


def rule_settings_of(language: LanguageFile, source: str) -> RuleSettings:
    """Return the thresholds and levels one language file states.

    Example:
        >>> general = shipped_general_layer()
        >>> language = shipped_python_language_file(general)
        >>> settings = rule_settings_of(language, "rules/python.json")
        >>> str(settings.levels[SmellId("SMELL-C1")])
        'error'
    """
    return RuleSettings(rule_thresholds_of(language, source), language.levels)


def shipped_rule_settings() -> RuleSettings:
    """Return the thresholds and levels ``rules/python.json`` states.

    Example:
        >>> shipped_rule_settings().thresholds.statement_limit
        10
    """
    language = shipped_python_language_file(shipped_general_layer())
    source = shipped_file_source(PYTHON_LANGUAGE_FILE_NAME)
    return rule_settings_of(language, source)


def rule_settings_from_argument(config_path: str | None) -> RuleSettings:
    """Return the thresholds and levels of the language file a run
    reads, or exit 2.

    With no ``--config`` the shipped ``rules/python.json`` is the
    source. A named file is checked against the checker's version
    first, so a file for another guideline gets the version advice, not
    the schema error the current registry would raise. It is then
    checked against the shipped general layer, and replaces the shipped
    language file whole.

    Example:
        >>> rule_settings_from_argument(None) == SHIPPED_RULE_SETTINGS
        True
    """
    try:
        return configured_rule_settings(config_path)
    except RejectedArgument as rejection:
        exit_on_a_rejected_argument(rejection)


def configured_rule_settings(config_path: str | None) -> RuleSettings:
    """Load rule settings or raise `RejectedArgument`.

    Example:
        >>> configured_rule_settings(None) == SHIPPED_RULE_SETTINGS
        True
    """
    if config_path is None:
        return SHIPPED_RULE_SETTINGS
    try:
        text = Path(config_path).read_text(encoding="utf-8")
        reject_a_guideline_version_mismatch(
            guideline_version_from_json_text(text, config_path),
            config_path,
            version(CHECKER_DISTRIBUTION),
        )
        general = shipped_general_layer()
        language = language_file_from_json_text(text, config_path, general)
        return rule_settings_of(language, config_path)
    except (OSError, ValueError) as rejection:
        raise RejectedArgument(str(rejection)) from rejection


# Read once at import: a corrupt shipped registry should stop the
# program here, not at whichever detector happens to want a number
# first.
SHIPPED_RULE_SETTINGS = shipped_rule_settings()
SHIPPED_RULE_THRESHOLDS = SHIPPED_RULE_SETTINGS.thresholds
