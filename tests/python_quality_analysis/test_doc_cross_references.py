"""Tests pinning the code -> docs references emitted by the checker.

``json_report.FIX_REFERENCE_OF_SMELL`` maps each detectable smell ID
to the page of one transformation under ``docs/transformations/``. That
path is the load-bearing coupling between the code and the pages: it is
baked into every JSON record's ``fix_ref`` and shown to users, yet the
markdown link checker (lychee) only scans ``*.md`` and never sees it. If
a page is removed the path rots silently. These tests close that gap by
resolving each emitted path against the pages on disk, and by asserting
every detected smell ID has a page under ``docs/smells/``.

Resolving a path only proves the link lands somewhere real. Which
transformation actually answers a given smell is a human decision, and
it is already recorded upstream of the code, in the ``**How to fix:**``
line of that smell's page. ``FIX_REFERENCE_OF_SMELL`` is derived from
the same decision, so the expected value is read back from the page
here rather than from the table under test — otherwise a
mapping pointing at the wrong (but existing) transformation would ship
green.
"""

import ast
import re
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import NamedTuple
from xml.etree import ElementTree

import pytest
from fake_rule_ids import fake_smell_id, fake_transformation_id

from markdown_structure.rendered_tree import (
    headings,
    rendered_tree,
    visible_text,
)
from python_quality_analysis.json_report import FIX_REFERENCE_OF_SMELL
from python_quality_analysis.language_derivation import LanguageFile
from python_quality_analysis.registry_files import (
    GENERAL_LAYER_FILE_NAME,
    language_file_from_path,
    registry_directory,
    shipped_file_source,
    shipped_general_layer,
)
from python_quality_analysis.rule_registry import SmellId
from python_quality_analysis.transformation_pages import (
    TRANSFORMATION_DIRECTORY,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SMELL_DIRECTORY = "docs/smells"
_DETECTOR_PACKAGE = "src/python_quality_analysis"

_SMELL_ID_LITERAL = re.compile(r"SMELL-[A-Z0-9]+")
# A heading that names a rule reads "<ID>: <name>".
_TITLE_ID_SEPARATOR = ":"
_RETIRED_NAME = "retired"
_FIX_LABEL = "How to fix:"
_TRANSFORMATION_PAGE_DIRECTORY = "transformations"


def _rendered_page(doc_relative_path: str) -> ElementTree.Element:
    """The element tree of one doc file."""
    markdown = (REPO_ROOT / doc_relative_path).read_text(encoding="utf-8")
    return rendered_tree(markdown)


def _smell_page(smell_id: str) -> str:
    """The path of one smell's page, relative to the repository root."""
    return f"{SMELL_DIRECTORY}/{smell_id}.md"


def _heading_parts(heading: ElementTree.Element) -> tuple[str, str] | None:
    """The smell ID a heading opens with and the name after it, or None
    when the heading names no smell."""
    rule_id, separator, name = visible_text(heading).partition(
        _TITLE_ID_SEPARATOR
    )
    if not separator or _SMELL_ID_LITERAL.fullmatch(rule_id) is None:
        return None
    return rule_id, name.strip()


def _smell_headings() -> list[tuple[str, str]]:
    """The smell ID and name of every heading on every smell page.

    A ``# ...`` line inside a code block is a code comment, not a
    heading, so the headings come from the rendered page.
    """
    paths = sorted((REPO_ROOT / SMELL_DIRECTORY).glob("SMELL-*.md"))
    parts = (
        _heading_parts(heading)
        for path in paths
        for heading in headings(
            _rendered_page(path.relative_to(REPO_ROOT).as_posix())
        )
    )
    return [part for part in parts if part is not None]


def _documented_smell_ids() -> set[str]:
    """Smell IDs that have a page whose heading names them."""
    return {smell_id for smell_id, _ in _smell_headings()}


def _smell_id_spelled_by(node: ast.AST) -> str | None:
    """The smell ID a string constant spells, or None."""
    if not isinstance(node, ast.Constant):
        return None
    if not isinstance(node.value, str):
        return None
    if _SMELL_ID_LITERAL.fullmatch(node.value) is None:
        return None
    return node.value


def _smell_ids_named_in(source_path: Path) -> set[str]:
    """Smell IDs written as a bare string literal in one Python file."""
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    spelled = (_smell_id_spelled_by(node) for node in ast.walk(tree))
    return {smell_id for smell_id in spelled if smell_id is not None}


def _emittable_smell_ids() -> set[str]:
    """Smell IDs the detector package can put in a report.

    An ID reaches a record only as a hard-coded literal: a detector
    passes ``smell_id="SMELL-H1"`` when it builds a ``Violation``, and
    each record builder in ``json_report`` writes the pair directly. No
    ID is computed or assembled, so an ID this scan does not find cannot
    be emitted by any code path — which is what makes the absence
    evidence rather than a proxy.

    Matching the whole literal against the ID shape is deliberate: a
    docstring that discusses a retired ID in a sentence is prose, not an
    emission, and stays out of the set.
    """
    sources = sorted((REPO_ROOT / _DETECTOR_PACKAGE).rglob("*.py"))
    return set().union(*(_smell_ids_named_in(path) for path in sources))


def _smell_ids_reported_in(source_path: Path) -> set[str]:
    """Smell IDs one Python file writes into a finding's ``smell_id``.

    A finding gets its ID in one of two spellings: a ``Violation``
    built with ``smell_id="SMELL-H1"``, or a record dict holding the
    pair ``"smell_id": "SMELL-C1"``. A literal anywhere else names a
    rule without reporting it, as a threshold's or a fix reference's
    key does.
    """
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    keyword_values = (
        keyword.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        for keyword in node.keywords
        if keyword.arg == "smell_id"
    )
    dict_values = (
        value
        for node in ast.walk(tree)
        if isinstance(node, ast.Dict)
        for key, value in zip(node.keys, node.values)
        if isinstance(key, ast.Constant) and key.value == "smell_id"
    )
    spelled = (
        _smell_id_spelled_by(value)
        for value in (*keyword_values, *dict_values)
    )
    return {smell_id for smell_id in spelled if smell_id is not None}


def _reported_smell_ids() -> set[str]:
    """Smell IDs the detector package certainly puts in some finding.

    This is the narrow reading, where ``_emittable_smell_ids`` is the
    wide one: an ID found here is reported by a line that builds a
    finding, while an ID found only there may be a key of a lookup
    table. The two bound the set the checker emits from below and
    from above.
    """
    sources = sorted((REPO_ROOT / _DETECTOR_PACKAGE).rglob("*.py"))
    return set().union(*(_smell_ids_reported_in(path) for path in sources))


def _shipped_language_files() -> Mapping[str, LanguageFile]:
    """Every language file in ``rules/``, keyed by its file stem."""
    general = shipped_general_layer()
    paths = sorted(registry_directory().glob("*.json"))
    return {
        path.stem: language_file_from_path(
            path, shipped_file_source(path.name), general
        )
        for path in paths
        if path.name != GENERAL_LAYER_FILE_NAME
    }


def _retired_smell_ids() -> set[str]:
    """Smell IDs whose page records them as retired.

    A retired page exists so a reader who meets the ID in an old report
    or CHANGELOG entry finds out what happened to it. It prescribes no
    fix, because the rule it named no longer produces a verdict — so
    the tests below hold it to the opposite requirement: no fix
    paragraph, and no detector emitting it.
    """
    return {
        smell_id
        for smell_id, name in _smell_headings()
        if name == _RETIRED_NAME
    }


def _page_id(fix_ref: str) -> str:
    """The transformation ID a ``fix_ref`` page path names."""
    return PurePosixPath(fix_ref).stem


def _page_tree(smell_id: str) -> ElementTree.Element:
    """The element tree of one smell's page.

    Raises:
        LookupError: the smell has no page.
    """
    path = _smell_page(smell_id)
    if not (REPO_ROOT / path).is_file():
        raise LookupError(f"{smell_id} has no page at {path}")
    return _rendered_page(path)


def _is_fix_paragraph(paragraph: ElementTree.Element) -> bool:
    """Whether a paragraph opens with the bold ``How to fix:`` label."""
    if paragraph.text or len(paragraph) == 0:
        return False
    label = paragraph[0]
    return label.tag == "strong" and visible_text(label) == _FIX_LABEL


def _fix_paragraphs(page: ElementTree.Element) -> list[ElementTree.Element]:
    """Every ``**How to fix:**`` paragraph on one page."""
    return [p for p in page.iter("p") if _is_fix_paragraph(p)]


def _transformation_id(href: str) -> str | None:
    """The transformation ID a link target names, or None when it
    names no transformation page."""
    target = PurePosixPath(href)
    if target.parent.name != _TRANSFORMATION_PAGE_DIRECTORY:
        return None
    return target.stem


def _prescribed_fix_pages(
    page: ElementTree.Element, smell_id: str
) -> set[str]:
    """Transformation pages one smell's page prescribes as its fix.

    This is the oracle for ``FIX_REFERENCE_OF_SMELL``: the
    ``**How to fix:**`` paragraph is where a human recorded which
    transformation answers the smell, and the table in the code only
    derives from it. A smell may legitimately offer more than one
    transformation, hence a set of transformation IDs.

    Raises:
        LookupError: the page prescribes no transformation.
    """
    paragraphs = _fix_paragraphs(page)[:1]
    found = (
        _transformation_id(link.get("href", ""))
        for paragraph in paragraphs
        for link in paragraph.iter("a")
    )
    pages = {transformation for transformation in found if transformation}
    if not pages:
        raise LookupError(
            f"{_smell_page(smell_id)} prescribes no "
            f"transformation page in its '{_FIX_LABEL}' paragraph"
        )
    return pages


DOCUMENTED_SMELL_IDS = _documented_smell_ids()
EMITTABLE_SMELL_IDS = _emittable_smell_ids()
REPORTED_SMELL_IDS = _reported_smell_ids()
LANGUAGE_FILES = _shipped_language_files()
RETIRED_SMELL_IDS = _retired_smell_ids()
ACTIVE_SMELL_IDS = DOCUMENTED_SMELL_IDS - RETIRED_SMELL_IDS


@pytest.mark.parametrize("smell_id", sorted(FIX_REFERENCE_OF_SMELL))
def test_fix_ref_names_a_transformation_page(smell_id: str) -> None:
    fix_ref = FIX_REFERENCE_OF_SMELL[SmellId(smell_id)]
    page_path = PurePosixPath(fix_ref)
    assert str(page_path.parent) == TRANSFORMATION_DIRECTORY
    page = REPO_ROOT / fix_ref
    assert page.is_file(), f"{smell_id} fix_ref names {fix_ref}, no file"
    titles = [
        visible_text(heading).partition(_TITLE_ID_SEPARATOR)[0]
        for heading in rendered_tree(page.read_text(encoding="utf-8")).iter(
            "h1"
        )
    ]
    assert titles == [page_path.stem], (
        f"{smell_id} fix_ref names {fix_ref}, whose title names "
        f"{titles} rather than {page_path.stem} alone"
    )


@pytest.mark.parametrize("smell_id", sorted(FIX_REFERENCE_OF_SMELL))
def test_detected_smell_has_a_page(smell_id: str) -> None:
    assert smell_id in DOCUMENTED_SMELL_IDS, (
        f"{smell_id} is detected in code but has no page in {SMELL_DIRECTORY}"
    )


@pytest.mark.parametrize("smell_id", sorted(FIX_REFERENCE_OF_SMELL))
def test_fix_ref_matches_the_transformation_the_page_prescribes(
    smell_id: str,
) -> None:
    page = _page_id(FIX_REFERENCE_OF_SMELL[SmellId(smell_id)])
    prescribed = _prescribed_fix_pages(_page_tree(smell_id), smell_id)
    assert page in prescribed, (
        f"{smell_id} emits fix_ref {page}, but {_smell_page(smell_id)} "
        f"prescribes {sorted(prescribed)} for it. The page is the oracle: "
        f"change how "
        f"json_report.py derives the reference, or the registry if the "
        f"mapping itself is wrong"
    )


# The test above reads the ``**How to fix:**`` paragraph, but only for
# the smells FIX_REFERENCE_OF_SMELL lists. The notation of the remaining
# pages would drift unchecked and surface much later, on whoever adds a
# detector for one of them. This test holds every documented page to
# the notation instead.
#
# Exactly one paragraph, not at least one: _prescribed_fix_pages reads
# only the first, so a second prescription appended to a page would be
# read by nobody. Pages are deliberately not required: a smell whose
# registry entry has an empty fix_ref prescribes a fix that no
# transformation page covers.
@pytest.mark.parametrize("smell_id", sorted(ACTIVE_SMELL_IDS))
def test_every_smell_page_states_how_to_fix(smell_id: str) -> None:
    fix_lines = _fix_paragraphs(_page_tree(smell_id))
    assert len(fix_lines) == 1, (
        f"{_smell_page(smell_id)} has {len(fix_lines)} "
        f"'{_FIX_LABEL}' paragraphs; exactly one is required, because "
        f"_prescribed_fix_pages reads that paragraph as the oracle for "
        f"FIX_REFERENCE_OF_SMELL"
    )


# A retired ID is the one case where an absent fix paragraph is correct,
# so the exemption above is only safe while "retired" also means "not
# detected". These two tests carry that: reviving C2 in the code, or
# quietly dropping its page, turns one of them red instead of
# slipping through the exemption.
@pytest.mark.parametrize("smell_id", sorted(RETIRED_SMELL_IDS))
def test_retired_smell_prescribes_no_fix(smell_id: str) -> None:
    fix_lines = _fix_paragraphs(_page_tree(smell_id))
    assert fix_lines == [], (
        f"{_smell_page(smell_id)} is headed 'retired' but states a "
        f"'{_FIX_LABEL}' paragraph. A retired ID names no violation, so it "
        f"prescribes nothing: drop the paragraph, or drop 'retired' from the "
        f"heading and give the rule a detector again"
    )


@pytest.mark.parametrize("smell_id", sorted(RETIRED_SMELL_IDS))
def test_retired_smell_has_no_fix_reference(smell_id: str) -> None:
    assert smell_id not in FIX_REFERENCE_OF_SMELL, (
        f"{smell_id} is recorded as retired in {_smell_page(smell_id)}, yet "
        f"json_report.FIX_REFERENCE_OF_SMELL still maps it to a fix. A "
        f"retired ID names no violation, so nothing fixes it: drop the "
        f"entry, or drop 'retired' from the heading and give the rule a "
        f"detector again"
    )


# FIX_REFERENCE_OF_SMELL absence is not enough on its own: a detector
# emitting a retired ID fails only at run time, and only on input
# that reaches it. The scan below fails before any input does.
@pytest.mark.parametrize("smell_id", sorted(RETIRED_SMELL_IDS))
def test_retired_smell_is_not_emitted_by_any_detector(smell_id: str) -> None:
    assert smell_id not in EMITTABLE_SMELL_IDS, (
        f"{smell_id} is recorded as retired in {_smell_page(smell_id)}, yet "
        f"{_DETECTOR_PACKAGE} still names it as a smell ID, so some code path "
        f"can report it. Remove the detector, or drop 'retired' from the "
        f"heading"
    )


class EmittedSmellIds(NamedTuple):
    """The IDs one language's checker emits, bounded on both sides.

    ``at_most`` holds every ID the checker could emit, and
    ``at_least`` every ID it certainly emits. A language file's
    ``checked_rules`` equal to both is equal to the emitted set,
    which lies between them.
    """

    at_least: frozenset[str]
    at_most: frozenset[str]


# This repository ships a checker for Python only, so TypeScript's
# emitted set is empty by construction, not by a scan. A TypeScript
# checker added here must replace this entry with a scan over its
# own sources, or the tests below keep passing on a TypeScript file
# that declares nothing it checks.
EMITTED_BY_LANGUAGE: Mapping[str, EmittedSmellIds] = {
    "python": EmittedSmellIds(
        at_least=frozenset(REPORTED_SMELL_IDS),
        at_most=frozenset(EMITTABLE_SMELL_IDS),
    ),
    "typescript": EmittedSmellIds(
        at_least=frozenset(),
        at_most=frozenset(),
    ),
}


def test_every_language_file_states_what_its_checker_emits() -> None:
    assert set(EMITTED_BY_LANGUAGE) == set(LANGUAGE_FILES), (
        f"EMITTED_BY_LANGUAGE covers {sorted(EMITTED_BY_LANGUAGE)}, but "
        f"rules/ holds language files {sorted(LANGUAGE_FILES)}. A language "
        f"file's checked_rules is a claim about a checker, so each one needs "
        f"the set of IDs that checker emits to be compared against"
    )


@pytest.mark.parametrize("language", sorted(EMITTED_BY_LANGUAGE))
def test_checked_rules_names_no_rule_the_checker_does_not_emit(
    language: str,
) -> None:
    checked = LANGUAGE_FILES[language].checked_rules
    never_emitted = sorted(checked - EMITTED_BY_LANGUAGE[language].at_least)
    assert never_emitted == [], (
        f"rules/{language}.json lists {never_emitted} in "
        f"checked_rules, but no line in {_DETECTOR_PACKAGE} reports "
        f"them. Add the detector, or move the ID out of checked_rules"
    )


@pytest.mark.parametrize("language", sorted(EMITTED_BY_LANGUAGE))
def test_the_checker_emits_no_rule_checked_rules_omits(
    language: str,
) -> None:
    checked = LANGUAGE_FILES[language].checked_rules
    undeclared = sorted(EMITTED_BY_LANGUAGE[language].at_most - checked)
    assert undeclared == [], (
        f"{_DETECTOR_PACKAGE} can report {undeclared}, which "
        f"rules/{language}.json does not list in checked_rules. A "
        f"report would carry an ID the registry gives no fix for. Add "
        f"the ID to checked_rules, or remove it from the detector"
    )


# json_report reads FIX_REFERENCE_OF_SMELL without a default, so an
# emitted ID missing from it fails the report. The two tests above make
# the emitted IDs exactly checked_rules, and this one makes
# FIX_REFERENCE_OF_SMELL cover exactly that set.
def test_fix_references_cover_exactly_the_checked_rules() -> None:
    checked = LANGUAGE_FILES["python"].checked_rules
    assert set(FIX_REFERENCE_OF_SMELL) == checked, (
        f"FIX_REFERENCE_OF_SMELL maps {sorted(FIX_REFERENCE_OF_SMELL)}, but "
        f"rules/python.json checks {sorted(checked)}"
    )


# ----------------------------------------------------------------------
# The page reader above is what the test trusts, so it is tested
# itself, against pages small enough to check by eye.
# ----------------------------------------------------------------------

FAKE_SMELL = fake_smell_id("X1")
NINTH_PAGE = fake_transformation_id("91")
FIRST_PAGE = fake_transformation_id("92")
SECOND_PAGE = fake_transformation_id("93")

_ONE_LINK_PAGE = rendered_tree(
    f"# {FAKE_SMELL}: First Smell\n"
    "**Trigger:** something happens.\n"
    "\n"
    "**How to fix:** Do it. See"
    f" [{NINTH_PAGE}: Ninth](../transformations/{NINTH_PAGE}.md).\n"
)
_WRAPPED_PAGE = rendered_tree(
    f"# {FAKE_SMELL}: Second Smell\n"
    f"**How to fix:** Either [{FIRST_PAGE}](../transformations/"
    f"{FIRST_PAGE}.md) or\n"
    f"[{SECOND_PAGE}](../transformations/{SECOND_PAGE}.md), depending on\n"
    "the cause.\n"
)
_LINK_OUTSIDE_THE_FIX_PAGE = rendered_tree(
    f"# {FAKE_SMELL}: Third Smell\n"
    "**How to fix:** Rename it; no transformation covers this.\n"
    "\n"
    f"A related rewrite is [{NINTH_PAGE}](../transformations/"
    f"{NINTH_PAGE}.md).\n"
)


class TestPrescribedFixPages:
    def test_reads_the_page_the_fix_paragraph_links(self) -> None:
        assert _prescribed_fix_pages(_ONE_LINK_PAGE, FAKE_SMELL) == {
            NINTH_PAGE
        }

    def test_collects_every_page_of_a_wrapped_paragraph(self) -> None:
        pages = _prescribed_fix_pages(_WRAPPED_PAGE, FAKE_SMELL)
        assert pages == {FIRST_PAGE, SECOND_PAGE}

    def test_does_not_read_a_link_outside_the_fix_paragraph(self) -> None:
        # The fix paragraph prescribes nothing; a later paragraph's
        # link must not be read as the fix.
        with pytest.raises(LookupError):
            _prescribed_fix_pages(_LINK_OUTSIDE_THE_FIX_PAGE, FAKE_SMELL)

    def test_an_absent_page_fails_loudly(self) -> None:
        with pytest.raises(LookupError):
            _page_tree(fake_smell_id("X9"))
