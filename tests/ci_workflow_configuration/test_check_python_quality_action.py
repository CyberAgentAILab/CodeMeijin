"""Test the verdict and the report of the check-python-quality action.

The action's step script runs here as the action runs it: from a fresh
git repository that stands in for the caller's checkout, with each input
in the environment variable action.yml maps it to. The checker runs for
real, from this repository, the way the action runs it from its own
downloaded copy.

The expected outcomes are the contract of issue #751, not observations
of the script:

- ``fail-on-violation: 'false'`` turns exit 1, violations found, into
  success.
- Exit 2, a language file the checker refuses, fails the step for every
  value of ``fail-on-violation``: the checker writes no report then, so
  a green step would hide that nothing was checked.
- With ``report-path`` set and no tracked Python file, the file still
  holds a report with no violation.

The rule level cases follow the two-release sequence from issue #836.
The warning is visible before the rule can fail the step, and the same
rule at the error level passes once the caller fixes the violation.
"""

import json
import os
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
ACTION_DIRECTORY = REPO_ROOT / ".github" / "actions" / "check-python-quality"
STEP_SCRIPT = ACTION_DIRECTORY / "check-python-quality.sh"
SHIPPED_LANGUAGE_FILE = REPO_ROOT / "rules" / "python.json"

REPORT_NAME = "quality.json"

# Six parameters against the shipped parameter_limit of 5: SMELL-H1.
VIOLATING_SOURCE = (
    "def build(first, second, third, fourth, fifth, sixth):\n"
    "    return first\n"
)
CLEAN_SOURCE = "def build(first):\n    return first\n"

EXIT_SUCCESS = 0
EXIT_VIOLATIONS = 1
EXIT_REFUSED = 2


@pytest.fixture(scope="module")
def checker_environment(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[Path]:
    """Give the checker a virtual environment of its own.

    ``uv run --no-dev`` syncs the project environment to the checker's
    packages alone. Run against this repository's ``.venv``, it would
    uninstall pytest from under the running test session.
    """
    yield tmp_path_factory.mktemp("checker-venv")


def make_checkout(root: Path, sources: dict[str, str]) -> Path:
    checkout = root / "checkout"
    checkout.mkdir()
    for name, source in sources.items():
        (checkout / name).write_text(source)
    subprocess.run(["git", "init", "--quiet"], cwd=checkout, check=True)
    subprocess.run(["git", "add", "--all"], cwd=checkout, check=True)
    return checkout


def run_step(
    checkout: Path, checker_environment: Path, inputs: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    action_inputs = {
        "EXCLUDE_PATHS": "",
        "LANGUAGE_FILE": "",
        "REPORT_PATH": "",
        "FAIL_ON_VIOLATION": "true",
    } | inputs
    inherited = {
        name: value
        for name, value in os.environ.items()
        if name != "VIRTUAL_ENV"
    }
    environment = (
        inherited
        | action_inputs
        | {
            "GITHUB_ACTION_PATH": str(ACTION_DIRECTORY),
            "GITHUB_WORKSPACE": str(checkout),
            "UV_PROJECT_ENVIRONMENT": str(checker_environment),
        }
    )
    return subprocess.run(
        ["bash", str(STEP_SCRIPT)],
        cwd=checkout,
        env=environment,
        capture_output=True,
        text=True,
    )


def read_smell_ids(report_file: Path) -> list[str]:
    report = json.loads(report_file.read_text())
    return [violation["smell_id"] for violation in report["violations"]]


@dataclass(frozen=True)
class ReportCase:
    """One row of the decision table: inputs and the asked outcome."""

    source: str
    fail_on_violation: str
    expected_status: int
    expected_smell_ids: list[str]


REPORT_CASES = {
    "clean": ReportCase(CLEAN_SOURCE, "true", EXIT_SUCCESS, []),
    "violation-fails": ReportCase(
        VIOLATING_SOURCE, "true", EXIT_VIOLATIONS, ["SMELL-H1"]
    ),
    "violation-left-to-caller": ReportCase(
        VIOLATING_SOURCE, "false", EXIT_SUCCESS, ["SMELL-H1"]
    ),
}


@pytest.mark.parametrize(
    "case", list(REPORT_CASES.values()), ids=list(REPORT_CASES)
)
def test_report_and_verdict(
    tmp_path: Path, checker_environment: Path, case: ReportCase
) -> None:
    checkout = make_checkout(tmp_path, {"module.py": case.source})
    inputs = {
        "REPORT_PATH": REPORT_NAME,
        "FAIL_ON_VIOLATION": case.fail_on_violation,
    }

    result = run_step(checkout, checker_environment, inputs)

    assert result.returncode == case.expected_status, result.stderr
    assert read_smell_ids(checkout / REPORT_NAME) == case.expected_smell_ids


def test_violation_without_report_prints_text(
    tmp_path: Path, checker_environment: Path
) -> None:
    checkout = make_checkout(tmp_path, {"module.py": VIOLATING_SOURCE})

    result = run_step(checkout, checker_environment, {})

    assert result.returncode == EXIT_VIOLATIONS, result.stderr
    assert "SMELL-H1" in result.stdout
    assert not result.stdout.lstrip().startswith("{")


@dataclass(frozen=True)
class RuleLevelCase:
    """Expected step verdict and log for one stage of the rollout."""

    source: str
    level: str
    expected_status: int
    expected_log_line: str


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            RuleLevelCase(
                VIOLATING_SOURCE,
                "warn",
                EXIT_SUCCESS,
                "[SMELL-H1] HIGH warn  module.py:1  build",
            ),
            id="warn-violation",
        ),
        pytest.param(
            RuleLevelCase(
                VIOLATING_SOURCE,
                "error",
                EXIT_VIOLATIONS,
                "[SMELL-H1] HIGH error  module.py:1  build",
            ),
            id="error-violation",
        ),
        pytest.param(
            RuleLevelCase(
                CLEAN_SOURCE, "error", EXIT_SUCCESS, "No violations found."
            ),
            id="error-fixed",
        ),
    ],
)
def test_rule_level_controls_verdict_and_log(
    tmp_path: Path, checker_environment: Path, case: RuleLevelCase
) -> None:
    language_file = json.loads(SHIPPED_LANGUAGE_FILE.read_text("utf-8"))
    language_file["levels"]["SMELL-H1"] = case.level
    checkout = make_checkout(
        tmp_path,
        {"module.py": case.source, "python.json": json.dumps(language_file)},
    )

    result = run_step(
        checkout, checker_environment, {"LANGUAGE_FILE": "python.json"}
    )

    assert result.returncode == case.expected_status, result.stderr
    assert case.expected_log_line in result.stdout.splitlines()


@pytest.mark.parametrize("fail_on_violation", ["true", "false"])
def test_refused_language_file_fails(
    tmp_path: Path, checker_environment: Path, fail_on_violation: str
) -> None:
    shipped = json.loads((REPO_ROOT / "rules" / "python.json").read_text())
    other_version = shipped | {"guideline_version": "0.0.1"}
    checkout = make_checkout(
        tmp_path,
        {
            "module.py": VIOLATING_SOURCE,
            "rules.json": json.dumps(other_version),
        },
    )
    inputs = {
        "LANGUAGE_FILE": "rules.json",
        "REPORT_PATH": REPORT_NAME,
        "FAIL_ON_VIOLATION": fail_on_violation,
    }

    result = run_step(checkout, checker_environment, inputs)

    assert result.returncode == EXIT_REFUSED, result.stderr


@pytest.mark.parametrize("report_name", ["-quality.json", "-"])
def test_report_path_is_read_as_a_path(
    tmp_path: Path, checker_environment: Path, report_name: str
) -> None:
    checkout = make_checkout(tmp_path, {"module.py": CLEAN_SOURCE})

    result = run_step(
        checkout, checker_environment, {"REPORT_PATH": report_name}
    )

    assert result.returncode == EXIT_SUCCESS, result.stderr
    assert read_smell_ids(checkout / report_name) == []
    # The log shows the report, not what cat read from standard input.
    assert '"violations"' in result.stdout


def test_no_python_file_writes_empty_report(
    tmp_path: Path, checker_environment: Path
) -> None:
    checkout = make_checkout(tmp_path, {"README.md": "# Not Python\n"})

    result = run_step(
        checkout, checker_environment, {"REPORT_PATH": REPORT_NAME}
    )

    assert result.returncode == EXIT_SUCCESS, result.stderr
    assert read_smell_ids(checkout / REPORT_NAME) == []


@pytest.mark.parametrize("fail_on_violation", ["True", "no", ""])
def test_unknown_fail_on_violation_is_refused(
    tmp_path: Path, checker_environment: Path, fail_on_violation: str
) -> None:
    checkout = make_checkout(tmp_path, {"module.py": CLEAN_SOURCE})

    result = run_step(
        checkout, checker_environment, {"FAIL_ON_VIOLATION": fail_on_violation}
    )

    assert result.returncode == EXIT_REFUSED
    assert "fail-on-violation" in result.stderr
