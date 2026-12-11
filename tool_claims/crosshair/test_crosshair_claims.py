"""Check that CrossHair still behaves as the Python guideline says it
does.

``docs/python/coding/executable_specifications.md`` makes claims about a
tool this repository does not control, so a new release can make a claim
false while the page stays the same. Each row of ``claims.csv`` is one
such claim, run against the latest release by the weekly workflow.

The expected verdicts come from the measurements recorded in issue #653,
not from running this code. A row that expects a confirmation or a clean
result sits next to a row whose unit carries a defect, so every budget
in the table is one the search was shown able to fail under.

Run it locally with the same tool set the workflow uses:

    uv run --with crosshair-tool \\
        python -m pytest tool_claims/crosshair --durations=0

Launch pytest through ``python -m``. The bare ``pytest`` entry point
runs on the project environment's interpreter rather than the
environment selected by ``--with``.
"""

import csv
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

import pytest
from crosshair.auditwall import enabled_auditwall
from crosshair.options import AnalysisKind

from tool_claims.crosshair.search_verdict import (
    SearchResult,
    Verdict,
    check_contract,
    compare_revisions,
)

CLAIMS_TABLE = Path(__file__).with_name("claims.csv")


class Claim(NamedTuple):
    claim: str
    command: str
    targets: list[str]
    budget: int
    analysis_kinds: list[AnalysisKind]
    expected: Verdict


def read_claims(table: Path) -> list[Claim]:
    """Read one claim per row of the table."""
    with table.open(encoding="utf-8", newline="") as table_file:
        rows = list(csv.DictReader(table_file))
    return [
        Claim(
            claim=row["claim"],
            command=row["command"],
            targets=row["targets"].split(),
            budget=int(row["budget"]),
            analysis_kinds=[
                AnalysisKind[kind]
                for kind in row["analysis_kind"].split(",")
                if kind
            ],
            expected=Verdict(row["expected"]),
        )
        for row in rows
    ]


def _measure_claim(claim: Claim) -> SearchResult:
    if claim.command == "check":
        (target,) = claim.targets
        return check_contract(target, claim.budget, claim.analysis_kinds)
    if claim.command == "diffbehavior":
        earlier_target, later_target = claim.targets
        return compare_revisions(earlier_target, later_target, claim.budget)
    raise ValueError(f"Unknown CrossHair command: {claim.command}")


CLAIMS = read_claims(CLAIMS_TABLE)


@pytest.fixture(autouse=True)
def _crosshair_auditwall(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # Installing the auditwall changes bytecode writes process-wide.
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    with enabled_auditwall():
        yield


@pytest.mark.parametrize(
    "claim", CLAIMS, ids=[f"{claim.claim}@{claim.budget}" for claim in CLAIMS]
)
def test_crosshair_gives_the_documented_verdict(claim: Claim) -> None:
    result = _measure_claim(claim)
    assert result.verdict == claim.expected, result.evidence


def test_revision_search_does_not_reuse_path_exhaustion() -> None:
    revision_module = "tool_claims.crosshair.units.revisions"
    exhaustion_budget = 50
    limited_budget = 1
    exhausted = compare_revisions(
        f"{revision_module}.magnitude_before",
        f"{revision_module}.magnitude_rewritten",
        exhaustion_budget,
    )
    assert exhausted.verdict is Verdict.SAME_OVER_ALL_PATHS, exhausted.evidence
    unbounded_target = "tool_claims.crosshair.units.path_space.total"
    limited = compare_revisions(
        unbounded_target, unbounded_target, limited_budget
    )
    assert limited.verdict is Verdict.NO_DIFFERENCE_FOUND, limited.evidence
