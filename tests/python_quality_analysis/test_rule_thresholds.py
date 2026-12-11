"""Where a run's rule thresholds come from: exactly one language file.

The shipped ``rules/python.json`` is the source when ``--config`` names
no file, and a named file replaces it whole. The expected numbers are
the guideline's own, written from the triggers of the checklist rather
than read back from the file under test.
"""

from pathlib import Path

import pytest
from language_file_fixtures import (
    write_language_file_for_another_registry,
    write_language_file_for_guideline,
    write_language_file_with_level,
    write_language_file_with_value,
    write_language_file_without,
)

from python_quality_analysis.registry_files import registry_directory
from python_quality_analysis.rule_registry import SmellId
from python_quality_analysis.rule_thresholds import (
    SHIPPED_RULE_THRESHOLDS,
    RuleThresholds,
    rule_settings_from_argument,
)

GUIDELINE_THRESHOLDS = RuleThresholds(
    statement_limit=10, chain_limit=3, parameter_limit=5, nesting_limit=3
)


def test_the_shipped_language_file_states_the_guideline_thresholds() -> None:
    assert SHIPPED_RULE_THRESHOLDS == GUIDELINE_THRESHOLDS
    assert rule_settings_from_argument(None).thresholds == (
        GUIDELINE_THRESHOLDS
    )


def test_the_registry_is_the_checkout_rules_directory() -> None:
    repository_root = Path(__file__).resolve().parents[2]
    assert registry_directory() == repository_root / "rules"


def test_a_named_language_file_replaces_the_shipped_one(
    tmp_path: Path,
) -> None:
    config = write_language_file_with_value(
        tmp_path, "SMELL-C1", "statement_limit", 8
    )
    assert rule_settings_from_argument(config).thresholds == (
        GUIDELINE_THRESHOLDS._replace(statement_limit=8)
    )


def test_a_named_language_file_states_the_levels_of_a_run(
    tmp_path: Path,
) -> None:
    config = write_language_file_with_level(tmp_path, "SMELL-H2", "warn")
    levels = rule_settings_from_argument(config).levels
    assert levels[SmellId("SMELL-H2")] == "warn"
    assert levels[SmellId("SMELL-C1")] == "error"


def test_a_file_without_a_value_the_checker_needs_exits_with_status_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A language that does not adopt SMELL-C4 states no chain_limit, and
    # the shipped file does not fill the gap: it is replaced, not
    # merged.
    config = write_language_file_without(tmp_path, "SMELL-C4")
    with pytest.raises(SystemExit) as rejection:
        rule_settings_from_argument(config)
    assert rejection.value.code == 2
    assert capsys.readouterr().err == (
        f"error: {config}: the checker measures SMELL-C4, and the file"
        " states no chain_limit for it\n"
    )


def test_a_file_for_another_guideline_version_exits_with_status_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # No release is numbered 0.0.0, so the running checker differs.
    config = write_language_file_for_guideline(tmp_path, "0.0.0")
    with pytest.raises(SystemExit) as rejection:
        rule_settings_from_argument(config)
    assert rejection.value.code == 2
    assert capsys.readouterr().err.startswith(
        f"error: {config} is written for guideline 0.0.0, and this checker is "
    )


def test_the_version_is_compared_before_the_schema(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # SMELL-C2 is retired, so the current registry rejects the file; a
    # file for another guideline must still get the version advice.
    config = write_language_file_for_another_registry(tmp_path, "0.0.0")
    with pytest.raises(SystemExit) as rejection:
        rule_settings_from_argument(config)
    assert rejection.value.code == 2
    assert capsys.readouterr().err.startswith(
        f"error: {config} is written for guideline 0.0.0, and this checker is "
    )


REJECTED_FILE_TEXTS = {
    "not JSON": "{not json",
    "not an object": "[]",
    "an empty object": "{}",
}


@pytest.mark.parametrize("case", sorted(REJECTED_FILE_TEXTS))
def test_an_invalid_language_file_exits_with_status_two(
    case: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config_file = tmp_path / "python.json"
    config_file.write_text(REJECTED_FILE_TEXTS[case], encoding="utf-8")
    with pytest.raises(SystemExit) as rejection:
        rule_settings_from_argument(str(config_file))
    assert rejection.value.code == 2
    assert capsys.readouterr().err.startswith(f"error: {config_file}: ")


def test_an_absent_language_file_exits_with_status_two(
    tmp_path: Path,
) -> None:
    with pytest.raises(SystemExit) as rejection:
        rule_settings_from_argument(str(tmp_path / "absent.json"))
    assert rejection.value.code == 2
