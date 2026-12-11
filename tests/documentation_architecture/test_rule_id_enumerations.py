"""No list of rule IDs is written by hand outside the registry files.

The registry in ``rules/`` names every rule. A list copied from it, in
code or in prose, is right on the day it is written and wrong on the day
a rule is added or retired, and nothing reports it. Code that needs the
rules reads them from the registry, a document that shows them is
generated from it, and prose names the registry instead of copying it.

A single ID is a reference, not a copy, and stays allowed: a test that
checks one rule's record names that rule. Two places may still hold a
list, each with a reason recorded below: an ``assert`` whose expected
value is a list, and a curated table that picks some rules on purpose.
Each entry must match exactly once: an entry that no longer matches
anything fails, so the allowlist cannot grow stale, and a second copy of
an allowed list fails, so one entry cannot cover two lists.

The second half of the file runs each scan on input of its own. A scan
that matches nothing would pass every check above while checking none.
"""

from collections import Counter
from pathlib import Path

import pytest
from fake_rule_ids import fake_smell_id, fake_transformation_id
from raw_registry_documents import smell_entries, transformation_ids
from rule_id_enumeration_scan import (
    IdCollection,
    ProseEnumeration,
    fake_id_calls,
    id_collections,
    markdown_enumerations,
    prose_enumerations,
    python_prose_lines,
    written_rule_ids,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PYTHON_SOURCES = sorted(
    path.relative_to(REPOSITORY_ROOT).as_posix()
    for directory in ("src", "tests")
    for path in (REPOSITORY_ROOT / directory).rglob("*.py")
)
SOURCE_DOCSTRINGS = [path for path in PYTHON_SOURCES if path.startswith("src")]
# The documents that held a list typed by hand before the registry
# existed, and the places a description of the checker is written.
NAMED_DOCUMENTS = [
    "CLAUDE.md",
    ".claude/skills/quality-fix/SKILL.md",
    "skills/quality-fix/SKILL.md",
    "src/python_quality_analysis/README.md",
    "examples/quality-analysis/README.md",
    "docs/git/setup-validation.md",
    ".github/actions/check-python-quality/action.yml",
    ".github/workflows/check-python-quality-reusable.yml",
    "scripts/setup-derivative-repo.sh",
    "rules/checklist_prose.md",
]

# Its docstrings spell out the fakes it builds, as examples.
FAKE_ID_BUILDERS_FILE = "tests/fake_rule_ids.py"

# Keyed by file and the test function holding the ``assert``, so the
# allowlist itself names no ID.
ASSERTED_ID_LISTS = {
    (
        "tests/python_quality_analysis/test_violation_detection.py",
        "test_reports_all_four_detectors",
    ): "The expected value of a test that runs every call-graph detector"
    " on one input; the IDs are what each detector must report.",
    (
        "tests/python_quality_analysis/test_violation_detection.py",
        "test_one_function_can_carry_several_smells",
    ): "The expected value pins the order of two findings on one"
    " function, which no registry field states.",
    (
        "tests/python_quality_analysis/test_check_quality_cli.py",
        "test_detects_all_five_smells_across_files",
    ): "The expected value of an end-to-end run over five files, each"
    " written to break one rule.",
}

# Keyed by file and the IDs the enumeration names, as written.
CURATED_PROSE_LISTS = {
    (
        "rules/checklist_prose.md",
        "C1 H1 H2",
    ): "The rules whose thresholds the cognitive-load definition derives."
    " #691 removes this list from the checklist frame.",
    (
        "rules/checklist_prose.md",
        "H12 H13",
    ): "The rules that send a reader to Specification SSoT. #691 removes"
    " this list from the checklist frame.",
}


def read(path: str) -> str:
    """Return the text of one file of the repository."""
    return (REPOSITORY_ROOT / path).read_text(encoding="utf-8")


def asserted_list_keys() -> Counter[tuple[str, str]]:
    """Return the file and function of every asserted ID list, with how
    many lists each function asserts."""
    return Counter(
        (path, collection.enclosing_function)
        for path in PYTHON_SOURCES
        for collection in id_collections(read(path))
        if collection.is_asserted
    )


def enumerations_of(path: str) -> list[ProseEnumeration]:
    """Return every prose enumeration in one file: in the docstrings
    and comments of a module, or in a markdown document."""
    if path.endswith(".py"):
        return prose_enumerations(python_prose_lines(read(path)))
    return markdown_enumerations(read(path))


def prose_list_keys() -> Counter[tuple[str, str]]:
    """Return the file and IDs of every prose enumeration, with how many
    times each one occurs."""
    return Counter(
        (path, enumeration.excerpt)
        for path in NAMED_DOCUMENTS + SOURCE_DOCSTRINGS
        for enumeration in enumerations_of(path)
    )


@pytest.mark.parametrize("path", PYTHON_SOURCES)
def test_no_collection_literal_lists_rule_ids(path: str) -> None:
    unasserted = [
        collection
        for collection in id_collections(read(path))
        if not collection.is_asserted
    ]
    assert unasserted == [], (
        f"{path} writes a list of rule IDs. Read the rules from the"
        " registry, or select one by its role with"
        " tests/raw_registry_documents.py"
    )


def test_each_asserted_id_list_has_a_recorded_reason() -> None:
    assert asserted_list_keys() == dict.fromkeys(ASSERTED_ID_LISTS, 1)


def test_no_prose_lists_rule_ids() -> None:
    found = prose_list_keys()
    unexplained = set(found) - set(CURATED_PROSE_LISTS)
    assert unexplained == set(), "Name the registry instead of listing its IDs"
    curated = {key: found[key] for key in CURATED_PROSE_LISTS}
    assert curated == dict.fromkeys(CURATED_PROSE_LISTS, 1)


def test_no_fake_id_is_a_real_one() -> None:
    builders = {
        "fake_smell_id": fake_smell_id,
        "fake_transformation_id": fake_transformation_id,
    }
    built = {
        builders[call.builder](call.argument)
        for path in PYTHON_SOURCES
        if path.startswith("tests")
        for call in fake_id_calls(read(path))
    }
    real = set(smell_entries()) | set(transformation_ids())
    assert built
    assert built & real == set()


def test_every_id_a_test_writes_out_is_a_real_one() -> None:
    real = set(smell_entries()) | set(transformation_ids())
    unknown = {
        (path, rule_id)
        for path in PYTHON_SOURCES
        if path.startswith("tests") and path != FAKE_ID_BUILDERS_FILE
        for rule_id in written_rule_ids(read(path))
        if rule_id not in real
    }
    assert unknown == set(), (
        "Build an ID the registry does not hold with tests/fake_rule_ids.py"
    )


# Each row is one shape of Python source, and whether the code scan
# must report it. The oracle is the rule: a list of two or more IDs is a
# copy of the registry, and one ID is a reference.
CODE_SHAPES = [
    pytest.param("x = ['SMELL-C1', 'SMELL-H2']", True, id="list"),
    pytest.param("x = ('T1', 'T4')", True, id="tuple-of-transformations"),
    pytest.param("x = {'SMELL-C1', 'SMELL-H2'}", True, id="set"),
    pytest.param("x = {'SMELL-C1': 1, 'SMELL-H2': 2}", True, id="dict-keys"),
    pytest.param("x = ['SMELL-C1']", False, id="one-id"),
    pytest.param("x = {'a': 'SMELL-C1', 'b': 'SMELL-H2'}", True, id="values"),
    pytest.param("x = ['C1', 'H2']", False, id="short-form-is-not-code"),
    pytest.param("x = 'SMELL-C1, SMELL-H2'", False, id="one-string"),
]


@pytest.mark.parametrize("source, is_reported", CODE_SHAPES)
def test_the_code_scan_reports_a_list_of_ids(
    source: str, is_reported: bool
) -> None:
    assert bool(id_collections(source)) == is_reported


def test_the_code_scan_marks_an_asserted_list_with_its_function() -> None:
    first, second = fake_smell_id("Z8"), fake_smell_id("Z9")
    source = f"def test_x():\n    assert y == {{'{first}', '{second}'}}\n"
    assert id_collections(source) == [
        IdCollection(2, (first, second), "test_x", True)
    ]


# Each row is one shape of Python source, and the IDs it writes out.
WRITTEN_ID_SHAPES = [
    pytest.param("x = 'SMELL-H2'", ["SMELL-H2"], id="one-id"),
    pytest.param("f(1, 'T3')", ["T3"], id="transformation"),
    pytest.param("x = 'SMELL-H10'", ["SMELL-H10"], id="two-digits"),
    pytest.param("x = 'SMELL-H3_prose.md'", ["SMELL-H3"], id="in-a-name"),
    pytest.param("x = fake_smell_id('Z9')", [], id="built-fake"),
    pytest.param("x = 'UTF8 T1x'", [], id="inside-a-word"),
]


@pytest.mark.parametrize("source, rule_ids", WRITTEN_ID_SHAPES)
def test_the_id_scan_finds_each_written_id(
    source: str, rule_ids: list[str]
) -> None:
    assert written_rule_ids(source) == rule_ids


# Each row is one shape of markdown prose, and whether the prose scan
# must report it.
PROSE_SHAPES = [
    pytest.param("Rules C1, C3 and C4 apply.", True, id="comma-and"),
    pytest.param("The checklist (H1–H13) applies.", True, id="range"),
    pytest.param("A C1/H1/H2 verdict.", True, id="slash"),
    pytest.param("`SMELL-H1` or `SMELL-H2`.", True, id="code-spans"),
    pytest.param("[C1](a.md), [H4](b.md)", True, id="links"),
    pytest.param("C4 (chains), H1 (width), H2 (depth)", True, id="dense"),
    pytest.param(
        "| ID |\n|----|\n| H4 — a |\n| H8 — b |", True, id="table-rows"
    ),
    pytest.param("| H4 — a |\n| H8 — b |", False, id="pipes-not-a-table"),
    pytest.param("- Rules\n  - T1: a\n  - T2: b", True, id="nested-list"),
    pytest.param("1. T1: a\n2. T2: b", True, id="numbered-list"),
    pytest.param("- T1: a\n- T2: b", True, id="list-items"),
    pytest.param("- T1: a\n\n- T2: b", True, id="loose-list"),
    pytest.param("- T1: a\n  more\n- T2: b", True, id="wrapped-item"),
    pytest.param("- T1: a\n\nText.\n\n- T2: b", False, id="two-lists"),
    pytest.param("Only SMELL-H2 applies.", False, id="one-id"),
    pytest.param("SMELL-C2 is absorbed by SMELL-H2.", False, id="cross-ref"),
    pytest.param("```\nC1, C3 and C4\n```", False, id="fenced-code"),
    pytest.param("| H4 — a |\ntext", False, id="one-row"),
]


@pytest.mark.parametrize("markdown, is_reported", PROSE_SHAPES)
def test_the_prose_scan_reports_a_list_of_ids(
    markdown: str, is_reported: bool
) -> None:
    assert bool(markdown_enumerations(markdown)) == is_reported


def test_the_prose_scan_reads_docstrings_and_comments_only() -> None:
    source = (
        '"""Detects C1, C3 and C4.\n\n'
        "Example:\n"
        "    >>> rules()\n"
        "    ['H1', 'H2', 'H10']\n"
        '"""\n'
        "RULES = 'C1, C3 and C4'  # also H1 and H2\n"
    )
    found = prose_enumerations(python_prose_lines(source))
    assert [enumeration.line for enumeration in found] == [1, 7]


def test_the_prose_scan_reads_a_list_in_an_indented_docstring() -> None:
    source = 'def f():\n    """Rules.\n\n    - C1: a\n    - H2: b\n    """\n'
    found = prose_enumerations(python_prose_lines(source))
    assert found == [ProseEnumeration(4, "C1 H2")]


def test_each_table_rules_on_both_verdicts() -> None:
    """Fail when a table stops covering one of the two answers.

    A table of reported shapes only passes against a scan that reports
    everything, and one of unreported shapes only passes against a scan
    that reports nothing.
    """
    for shapes in (CODE_SHAPES, PROSE_SHAPES):
        verdicts = [bool(shape.values[1]) for shape in shapes]
        assert any(verdicts)
        assert not all(verdicts)
