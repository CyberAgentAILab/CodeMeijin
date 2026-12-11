"""Regression tests pinning checker behavior over the example corpus.

examples/quality-analysis/ holds violation/compliant file pairs, one
directory per rule Python adopts, and ``rules/python.json``'s
``examples`` names every file. The verdict a file must receive depends
on whether the checker covers its rule:

- a rule in ``checked_rules``: its violation file is reported with
  exactly that rule's ID, and its compliant file with nothing;
- any other rule: neither file is reported at all. An example written
  to teach a rule no detector covers must not trip a detector for
  another rule, or it teaches the reader the wrong rule.

Every compliant file is reported with nothing. A rule Python does not
adopt has no example, so it has no directory. See
examples/quality-analysis/README.md for the corpus layout.
"""

import runpy
from pathlib import Path

import pytest

from python_quality_analysis.check_quality import (
    QualityCheckSettings,
    collect_quality_records,
)
from python_quality_analysis.registry_files import (
    shipped_general_layer,
    shipped_python_language_file,
)
from python_quality_analysis.rule_registry import SmellId

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "examples" / "quality-analysis"
VIOLATION_PREFIX = "violation_"
COMPLIANT_PREFIX = "compliant_"
SHIPPING_EXAMPLE = (
    EXAMPLES_DIR / "smell_h2_deep_nesting" / "compliant_nested_if.py"
)

PYTHON = shipped_python_language_file(shipped_general_layer())
EXAMPLES = [
    (smell_id, REPO_ROOT / path)
    for smell_id, paths in sorted(PYTHON.examples.items())
    for path in paths
]
VIOLATIONS = [
    (smell_id, path)
    for smell_id, path in EXAMPLES
    if path.name.startswith(VIOLATION_PREFIX)
]
CHECKED_VIOLATIONS = [
    (smell_id, path)
    for smell_id, path in VIOLATIONS
    if smell_id in PYTHON.checked_rules
]
UNCHECKED_VIOLATION_FILES = [
    path
    for smell_id, path in VIOLATIONS
    if smell_id not in PYTHON.checked_rules
]
COMPLIANT_FILES = [
    path for _, path in EXAMPLES if path.name.startswith(COMPLIANT_PREFIX)
]


def _fixture_id(path: Path) -> str:
    """Readable pytest ID: '<smell directory>/<file name>'."""
    return f"{path.parent.name}/{path.name}"


def _checked_violation_id(case: tuple[SmellId, Path]) -> str:
    return _fixture_id(case[1])


def _directory_smell_id(path: Path) -> SmellId:
    """The smell ID a fixture's directory name encodes."""
    smell_code = path.parent.name.split("_")[1]
    return SmellId(f"SMELL-{smell_code.upper()}")


def _repo_relative(path: Path) -> str:
    """Return the path as check-quality reports it.

    The path is repo-relative and uses posix separators.
    """
    return path.relative_to(REPO_ROOT).as_posix()


@pytest.fixture(scope="module")
def smells_by_file() -> dict[str, set[str]]:
    """Group the corpus's reported smell IDs by file."""
    settings = QualityCheckSettings(
        files=[str(path) for _, path in EXAMPLES], project_root=str(REPO_ROOT)
    )
    records = collect_quality_records(settings)
    grouped: dict[str, set[str]] = {}
    for record in records:
        grouped.setdefault(record["file"], set()).add(record["smell_id"])
    return grouped


@pytest.mark.parametrize("case", CHECKED_VIOLATIONS, ids=_checked_violation_id)
def test_a_checked_rule_violation_reports_exactly_its_smell(
    case: tuple[SmellId, Path], smells_by_file: dict[str, set[str]]
) -> None:
    smell_id, violation_file = case
    reported = smells_by_file.get(_repo_relative(violation_file), set())
    assert reported == {smell_id}


@pytest.mark.parametrize(
    "violation_file", UNCHECKED_VIOLATION_FILES, ids=_fixture_id
)
def test_an_unchecked_rule_violation_reports_nothing(
    violation_file: Path, smells_by_file: dict[str, set[str]]
) -> None:
    assert smells_by_file.get(_repo_relative(violation_file), set()) == set()


@pytest.mark.parametrize("compliant_file", COMPLIANT_FILES, ids=_fixture_id)
def test_compliant_file_reports_nothing(
    compliant_file: Path, smells_by_file: dict[str, set[str]]
) -> None:
    assert smells_by_file.get(_repo_relative(compliant_file), set()) == set()


def test_compliant_corpus_reports_no_violations() -> None:
    settings = QualityCheckSettings(
        files=[str(path) for path in COMPLIANT_FILES],
        project_root=str(REPO_ROOT),
    )
    assert collect_quality_records(settings) == []


def test_shipping_example_keeps_zero_cost_for_nan() -> None:
    """An unordered weight never enters the shipping calculation."""
    example_namespace = runpy.run_path(str(SHIPPING_EXAMPLE))
    classify_shipping_cost = example_namespace["classify_shipping_cost"]
    assert classify_shipping_cost(float("nan"), "domestic", False) == 0.0


def _variant_key(path: Path) -> str:
    """Directory-qualified variant name.

    Example: ``'smell_h2_deep_nesting/nested_if'``.
    """
    variant = path.stem.split("_", 1)[1]
    return f"{path.parent.name}/{variant}"


def test_fixture_files_form_exact_pairs() -> None:
    violation_variants = {_variant_key(path) for _, path in VIOLATIONS}
    compliant_variants = {_variant_key(path) for path in COMPLIANT_FILES}
    assert violation_variants == compliant_variants


def test_every_example_is_a_violation_or_a_compliant_file() -> None:
    named = {path for _, path in EXAMPLES}
    paired = {path for _, path in VIOLATIONS} | set(COMPLIANT_FILES)
    assert named == paired


def test_every_rule_python_adopts_names_examples() -> None:
    assert set(PYTHON.examples) == PYTHON.required_rules


def test_every_example_lives_in_its_rules_directory() -> None:
    misfiled = [
        _repo_relative(path)
        for smell_id, path in EXAMPLES
        if _directory_smell_id(path) != smell_id
    ]
    assert misfiled == []


def test_every_corpus_file_is_named_by_the_registry() -> None:
    """The direction ``reject_an_absent_example`` leaves open.

    That check fails a registry path naming no file; this one fails a
    file the registry does not name, which no test would run the
    checker over.
    """
    on_disk = set(EXAMPLES_DIR.rglob("*.py"))
    named = {path for _, path in EXAMPLES}
    assert on_disk == named
