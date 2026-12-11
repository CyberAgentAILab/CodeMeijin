"""Whether a language file's guideline version lets a checker read it.

The decision table states the verdict for each relation between the
version a file states and the checker's version. The shipped files are
compared with ``pyproject.toml`` read directly, because the installed
package metadata is stale until the environment is reinstalled.
"""

import json
import tomllib
from pathlib import Path
from typing import NamedTuple

import pytest

from python_quality_analysis.guideline_version import (
    reject_a_guideline_version_mismatch,
)
from python_quality_analysis.language_derivation import GuidelineVersion

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SHIPPED_LANGUAGE_FILES = ("python.json", "typescript.json")
CHECKER_VERSION = "10.1.0"
SOURCE = "team.json"


class VersionCase(NamedTuple):
    """One row: the version a file states and whether a run accepts
    it."""

    stated: GuidelineVersion | None
    is_accepted: bool


DECISION_TABLE = {
    "equal": VersionCase(GuidelineVersion("10.1.0"), True),
    "older release": VersionCase(GuidelineVersion("10.0.2"), False),
    "newer release": VersionCase(GuidelineVersion("10.2.0"), False),
    "tag spelling": VersionCase(GuidelineVersion("v10.1.0"), False),
    "absent": VersionCase(None, True),
}


def is_accepted(stated: GuidelineVersion | None) -> bool:
    """Return whether a run against ``CHECKER_VERSION`` reads the
    file."""
    try:
        reject_a_guideline_version_mismatch(stated, SOURCE, CHECKER_VERSION)
    except ValueError:
        return False
    return True


@pytest.mark.parametrize("row", sorted(DECISION_TABLE))
def test_a_file_is_read_only_when_its_version_is_the_checkers(
    row: str,
) -> None:
    case = DECISION_TABLE[row]
    assert is_accepted(case.stated) == case.is_accepted


def test_a_mismatch_names_the_file_and_both_versions() -> None:
    with pytest.raises(ValueError) as rejection:
        reject_a_guideline_version_mismatch(
            GuidelineVersion("10.0.2"), SOURCE, CHECKER_VERSION
        )
    assert str(rejection.value) == (
        "team.json is written for guideline 10.0.2, and this checker is"
        " 10.1.0.\n"
        "       Run the checker at v10.0.2, or update the file to 10.1.0."
    )


def project_version() -> str:
    """Return ``version`` from ``pyproject.toml``."""
    pyproject = (REPOSITORY_ROOT / "pyproject.toml").read_text("utf-8")
    version: str = tomllib.loads(pyproject)["project"]["version"]
    return version


@pytest.mark.parametrize("name", SHIPPED_LANGUAGE_FILES)
def test_a_shipped_file_states_the_project_version(name: str) -> None:
    text = (REPOSITORY_ROOT / "rules" / name).read_text("utf-8")
    assert json.loads(text)["guideline_version"] == project_version()
