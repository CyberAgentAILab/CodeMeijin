"""The three registry files, read through the normative schema.

``rules/quality_rules.json`` states each rule once, and
``rules/python.json``/``rules/typescript.json`` derive one language's
enforceable rules from it. ``spec/rule_registry.py`` is the normative
schema, so loading each file through it is the whole schema check: a
rule stated there is checked here without being transcribed, and a rule
it cannot state is one no file decides.

What is left for this module is what the schema does not reach — whether
the registry and the documents that quote it name the same rule set, and
whether the numbers the registry now holds match the file they move
from.
"""

import ast
import json
from collections.abc import Mapping
from pathlib import Path
from xml.etree import ElementTree

import pytest

from markdown_structure.rendered_tree import rendered_tree, visible_text
from spec.rule_registry import (
    GeneralLayer,
    LanguageFile,
    RegistryRejection,
    active_smells_of,
    general_layer_of,
    language_file_of,
    reject_a_sentence_naming_a_language,
    reject_an_absent_example,
    reject_an_unadopted_smell,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_DIRECTORY = REPO_ROOT / "rules"
GENERAL_LAYER_PATH = REGISTRY_DIRECTORY / "quality_rules.json"
SMELL_PAGES = REPO_ROOT / "docs" / "smells"
TRANSFORMATION_PAGES = REPO_ROOT / "docs" / "transformations"
CHECKLIST = REPO_ROOT / ".claude" / "rules" / "quality-checklist.md"

# A page title reads "<ID>: <name>".
TITLE_ID_SEPARATOR = ":"


def title_ids_of(page: Path) -> list[str]:
    """The ID each top-level heading of one page opens with."""
    tree = rendered_tree(page.read_text(encoding="utf-8"))
    return [
        visible_text(heading).partition(TITLE_ID_SEPARATOR)[0]
        for heading in tree.iter("h1")
    ]


# The checklist's rule tables head their first column "ID"; its table
# of reference documents does not.
RULE_TABLE_FIRST_HEADER = "ID"


def is_rule_table(table: ElementTree.Element) -> bool:
    """Whether a rendered table's first column is headed with the rule
    ID."""
    first_header = table.find("thead/tr/th")
    if first_header is None:
        return False
    return visible_text(first_header) == RULE_TABLE_FIRST_HEADER


def rule_table_ids_of(document: Path) -> list[str]:
    """The first cell of every body row of each rule table in one
    document."""
    tree = rendered_tree(document.read_text(encoding="utf-8"))
    rule_tables = [
        table for table in tree.iter("table") if is_rule_table(table)
    ]
    return [
        visible_text(row[0])
        for table in rule_tables
        for row in table.iterfind("tbody/tr")
    ]


def json_object_of(path: Path) -> Mapping[str, object]:
    """One registry file, parsed and no more.

    Every check of its shape belongs to the schema, so nothing is
    narrowed here: the loader is what decides whether the shape is
    legal.
    """
    parsed = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, Mapping):
        raise AssertionError(f"{path.name} does not hold a JSON object")
    return parsed


def string_constants_of(module: Path) -> set[str]:
    """Every string constant in one Python source file."""
    tree = ast.parse(module.read_text(encoding="utf-8"))
    return {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


# Loading at import means a file that breaks the schema fails collection
# with the source named, rather than failing one test and passing the
# rest on a value the schema rejects.
GENERAL = general_layer_of(json_object_of(GENERAL_LAYER_PATH))
LANGUAGES: Mapping[str, LanguageFile] = {
    path.stem: language_file_of(json_object_of(path), GENERAL)
    for path in sorted(REGISTRY_DIRECTORY.glob("*.json"))
    if path != GENERAL_LAYER_PATH
}
SMELL_IDS = sorted(GENERAL.smells)
ACTIVE_IDS = sorted(active_smells_of(GENERAL))
TRANSFORMATION_IDS = frozenset(GENERAL.transformations)
LANGUAGE_NAMES = sorted(LANGUAGES)


# --- The schema -------------------------------------------------------


@pytest.mark.parametrize("language", LANGUAGE_NAMES)
def test_a_language_file_satisfies_the_schema(language: str) -> None:
    """Every rule the schema states about one language file.

    The file is loaded at import, so reaching this test is the verdict.
    It is parametrized per language so a failure names the file.
    """
    assert LANGUAGES[language].required_rules


def test_the_cross_layer_rules_hold_over_every_language() -> None:
    """The three rules no single file decides.

    Every active rule is adopted somewhere, no rule sentence names a
    language, and every example path names a file that exists.
    """
    reject_an_unadopted_smell(GENERAL, LANGUAGES.values())
    reject_a_sentence_naming_a_language(GENERAL, LANGUAGE_NAMES)
    for language in LANGUAGES.values():
        reject_an_absent_example(language, REPO_ROOT)


def test_a_registry_that_breaks_the_schema_is_rejected() -> None:
    """The load above is a real gate, not a parse that accepts
    anything."""
    broken = {
        "smells": {"SMELL-C4": {"status": "active"}},
        "transformations": {},
    }
    with pytest.raises(RegistryRejection):
        general_layer_of(broken)


# --- The registry against the prose it generates ----------------------


def test_the_smell_pages_and_the_registry_name_the_same_smells() -> None:
    """Every smell page has an entry, and every entry has a page whose
    title names it — the retired one included, since its page reads
    from that entry."""
    titles = {
        page.stem: title_ids_of(page)
        for page in SMELL_PAGES.glob("SMELL-*.md")
    }
    assert sorted(titles) == SMELL_IDS
    assert all(found == [stem] for stem, found in titles.items())


def test_the_checklist_and_the_registry_name_the_same_smells() -> None:
    """The checklist writes an ID as the text of a link to its page, so
    the comparison restores the prefix the page spells out."""
    rows = rule_table_ids_of(CHECKLIST)
    assert sorted(f"SMELL-{row}" for row in rows) == ACTIVE_IDS


def test_the_pages_and_the_registry_name_the_same_transformations() -> None:
    """Every transformation page has an entry, and every entry has a
    page whose title names it."""
    titles = {
        page.stem: title_ids_of(page)
        for page in TRANSFORMATION_PAGES.glob("T*.md")
    }
    assert set(titles) == TRANSFORMATION_IDS
    assert all(found == [stem] for stem, found in titles.items())


def test_only_one_module_locates_the_registry_files() -> None:
    """One package module knows where the registry's files are.

    A second module spelling out a registry path would find the files a
    second way, and the two could disagree about which files a run
    reads. Prose may mention a file; only a string constant that equals
    a file name, or the directory name, is a path the code can open.
    """
    names = {path.name for path in REGISTRY_DIRECTORY.glob("*.json")}
    names.add(REGISTRY_DIRECTORY.name)
    locators = [
        module.name
        for module in sorted((REPO_ROOT / "src").rglob("*.py"))
        if names & string_constants_of(module)
    ]
    assert locators == ["registry_files.py"]


def test_the_general_layer_is_a_named_tuple_of_two_mappings() -> None:
    """The loaded registry is a record, so a consumer reads members not
    keys."""
    assert isinstance(GENERAL, GeneralLayer)
    assert sorted(GENERAL._fields) == ["smells", "transformations"]
