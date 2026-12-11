"""Laws the derivation obeys for every language file, not only for the
two.

``spec/rule_registry.py`` states the four laws of the derivation as
contracts, and a contract is checked on whatever input reaches it. The
two files in ``rules/`` reach them with two inputs, so the strategy
below generates the rest: which rules a language adopts, which of them
its checker reports, and what numbers it states.

Each of the four laws is also stated on the function that establishes
the value it speaks about, and CrossHair searches it there, which is the
stronger instrument. It does not reach the composed form on
``derived_rules_of``: building one record reads a severity letter out of
its ID, and no ID a search builds carries one, so the composed laws hold
over an empty record set and say nothing.
``docs/quality-assessment/rule_registry_schema.md`` states the
measurements.

These tests are what checks the composed form. They build a JSON
document with real IDs, run the whole loader, and let the contracts on
``derived_rules_of`` fire on the result. The last test below is a
metamorphic law rather than one of the contracts, so nothing searches it
at all.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from hypothesis import given, settings
from hypothesis import strategies as strategy_module

from spec.rule_registry import (
    DerivedRule,
    derived_rules_of,
    general_layer_of,
    language_file_of,
)

# The same registry the validation cases are read against, so a law and
# a row speak about one rule set.
SURROUNDING_REGISTRY_PATH = (
    Path(__file__).resolve().parents[2]
    / "spec"
    / "registry_validation_cases"
    / "smell_entry_neighbours.json"
)
SURROUNDING_DOCUMENT = json.loads(
    SURROUNDING_REGISTRY_PATH.read_text(encoding="utf-8")
)
SURROUNDING_REGISTRY = general_layer_of(SURROUNDING_DOCUMENT)

# The rules of the surrounding registry a checker may report: each is
# active and carries a fix reference. They are read from the file rather
# than named, so the inputs follow the registry. The file holds rules
# with a parameter and rules without one, so a generated file poses
# both a rule that needs a number and a rule that cannot take one.
ADOPTABLE_RULES = tuple(
    smell_id
    for smell_id, entry in SURROUNDING_DOCUMENT["smells"].items()
    if entry["status"] == "active" and entry.get("fix_ref")
)
PARAMETER_OF_RULE: Mapping[str, str] = {
    smell_id: name
    for smell_id in ADOPTABLE_RULES
    for name in SURROUNDING_DOCUMENT["smells"][smell_id].get("parameters", {})
}
EXAMPLE_PAIR = (
    "examples/quality-analysis/smell_h1_excessive_parameters/violation_six_positional.py",
    "examples/quality-analysis/smell_h1_excessive_parameters/compliant_six_positional.py",
)
SMALLEST_THRESHOLD = 1
LARGEST_THRESHOLD = 99


class LanguageCandidate(NamedTuple):
    """One drawn language file, before it is spelled as JSON."""

    required: tuple[str, ...]
    checked: tuple[str, ...]
    thresholds: Mapping[str, int]


def document_of(candidate: LanguageCandidate) -> Mapping[str, object]:
    """The candidate as a complete language file."""
    return {
        "paths": ["**/*.py"],
        "required_rules": list(candidate.required),
        "checked_rules": list(candidate.checked),
        "parameters": {
            smell_id: {
                PARAMETER_OF_RULE[smell_id]: candidate.thresholds[smell_id]
            }
            for smell_id in candidate.required
            if smell_id in PARAMETER_OF_RULE
        },
        "examples": {
            smell_id: list(EXAMPLE_PAIR) for smell_id in candidate.checked
        },
        "conventions": {},
    }


def derived_rules_from(
    candidate: LanguageCandidate,
) -> tuple[DerivedRule, ...]:
    """The rules one candidate derives, through the whole loader."""
    language = language_file_of(document_of(candidate), SURROUNDING_REGISTRY)
    return derived_rules_of(SURROUNDING_REGISTRY, language)


@strategy_module.composite
def language_candidates(draw: strategy_module.DrawFn) -> LanguageCandidate:
    """A valid language file over the surrounding registry."""
    required = draw(
        strategy_module.lists(
            strategy_module.sampled_from(ADOPTABLE_RULES),
            min_size=1,
            unique=True,
        )
    )
    checked = draw(
        strategy_module.lists(
            strategy_module.sampled_from(required),
            max_size=len(required),
            unique=True,
        )
    )
    thresholds = draw(
        strategy_module.fixed_dictionaries(
            {
                smell_id: strategy_module.integers(
                    min_value=SMALLEST_THRESHOLD, max_value=LARGEST_THRESHOLD
                )
                for smell_id in PARAMETER_OF_RULE
            }
        )
    )
    return LanguageCandidate(tuple(required), tuple(checked), thresholds)


@given(language_candidates())
@settings(max_examples=200)
def test_the_derivation_holds_to_its_contracts(
    candidate: LanguageCandidate,
) -> None:
    """Every generated file derives, so every contract on the way holds.

    The assertions are the contracts in ``spec/rule_registry.py``: a
    violated one raises before this returns. What is left to assert here
    is the count, which no contract states as a number.
    """
    assert len(derived_rules_from(candidate)) == len(set(candidate.required))


@given(language_candidates(), strategy_module.sampled_from(ADOPTABLE_RULES))
@settings(max_examples=200)
def test_adopting_one_more_rule_leaves_every_other_record_alone(
    candidate: LanguageCandidate, extra: str
) -> None:
    """Adopting one more rule adds one record and changes no other.

    A metamorphic law: it relates two runs rather than pinning one
    output, so it needs no expected value for either.
    """
    if extra in candidate.required:
        return
    widened = LanguageCandidate(
        candidate.required + (extra,), candidate.checked, candidate.thresholds
    )
    before = derived_rules_from(candidate)
    after = derived_rules_from(widened)
    assert [rule for rule in after if rule.smell_id != extra] == list(before)
    assert len(after) == len(before) + 1
