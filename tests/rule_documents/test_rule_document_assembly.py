"""What the generated documents must say, and what an edit to rules/
changes.

The oracles here are independent of the generator: the frontmatter each
language document had before the generator existed, the sentence the
registry states, and which documents a threshold may reach.
"""

from __future__ import annotations

import json
import posixpath
import re

import pytest
from fake_rule_ids import fake_smell_id, fake_transformation_id
from hypothesis import given, settings
from hypothesis import strategies as st

from markdown_structure.rendered_tree import (
    headings,
    rendered_tree,
    visible_text,
)
from python_quality_analysis.language_derivation import (
    LanguageFile,
    sentence_with_values,
)
from python_quality_analysis.registry_files import REPOSITORY_ROOT
from python_quality_analysis.rule_registry import (
    ActiveSmell,
    ParameterName,
    RuleSentence,
    SmellId,
    TransformationId,
)
from rule_documents.__main__ import (
    CHECKER_README_PATH,
    CHECKLIST_PATH,
    PLUGIN_CONTEXT_PATH,
    QUALITY_FIX_POINTER_PATH,
    QUALITY_FIX_SKILL_PATH,
    SMELL_INDEX_PATH,
    RegistryInputs,
    generated_documents,
    read_text,
    registry_inputs,
)
from rule_documents.checker_facts import quality_fix_markers
from rule_documents.document_assembly import (
    GENERATED_NOTICE,
    REGISTRY_MARKER,
    checklist_document,
    smell_pages,
    spliced,
    transformation_pages,
)
from rule_documents.rule_rendering import heading_anchor, neutral_sentence

PROPERTY_SETTINGS = settings(derandomize=True, max_examples=200)

# The frontmatter each document carried by hand. A change to it changes
# which files load the document, and nothing reports that, so it is
# pinned.
FRONTMATTER = {
    ".claude/rules/python.md": '---\npaths:\n  - "**/*.py"\n---\n',
    ".claude/rules/typescript.md": '---\npaths:\n  - "**/*.{ts,tsx}"\n---\n',
}
NESTING = SmellId("SMELL-H2")
NESTING_PAGE = "docs/smells/SMELL-H2.md"
INHERITANCE = SmellId("SMELL-H5")
INHERITANCE_PAGE = "docs/smells/SMELL-H5.md"
INHERITANCE_LIMIT = ParameterName("depth_limit")

SHIPPED = registry_inputs()


def texts_by_path(inputs: RegistryInputs) -> dict[str, str]:
    """Every generated document's text, keyed by its path."""
    return {
        document.path: document.text
        for document in generated_documents(inputs)
    }


def with_rule(
    inputs: RegistryInputs, smell_id: SmellId, rule: str
) -> RegistryInputs:
    """The inputs with one active smell's rule sentence replaced."""
    entry = inputs.general.smells[smell_id]
    assert isinstance(entry, ActiveSmell)
    smells = {
        **inputs.general.smells,
        smell_id: entry._replace(rule=RuleSentence(rule)),
    }
    return inputs._replace(general=inputs.general._replace(smells=smells))


def with_python_value(inputs: RegistryInputs, value: int) -> RegistryInputs:
    """The inputs with Python's inheritance limit set to ``value``."""
    python = inputs.languages["python"]
    parameters = {**python.parameters, INHERITANCE: {INHERITANCE_LIMIT: value}}
    languages = {
        **inputs.languages,
        "python": python._replace(parameters=parameters),
    }
    return inputs._replace(languages=languages)


@pytest.mark.parametrize("path", sorted(FRONTMATTER))
def test_a_language_document_keeps_its_frontmatter_byte_for_byte(
    path: str,
) -> None:
    assert texts_by_path(SHIPPED)[path].startswith(FRONTMATTER[path])


def test_a_rule_edit_reaches_every_document_that_states_it() -> None:
    edited = (
        "Control flow nests {nesting_limit} or more facts deep in a function."
    )
    neutral = (
        "Control flow nests `nesting_limit` or more facts deep in a function."
    )
    documents = texts_by_path(with_rule(SHIPPED, NESTING, edited))
    for path in (CHECKLIST_PATH, NESTING_PAGE, SMELL_INDEX_PATH):
        assert neutral in documents[path]
    for name, language in SHIPPED.languages.items():
        numbered = sentence_with_values(edited, language.parameters[NESTING])
        assert numbered in documents[f".claude/rules/{name}.md"]
        assert numbered in documents[PLUGIN_CONTEXT_PATH]


def test_a_python_threshold_reaches_python_the_smell_and_session() -> None:
    before = texts_by_path(SHIPPED)
    after = texts_by_path(with_python_value(SHIPPED, 7))
    changed = sorted(path for path in before if before[path] != after[path])
    assert changed == [
        ".claude/rules/python.md",
        INHERITANCE_PAGE,
        PLUGIN_CONTEXT_PATH,
    ]
    assert (
        "python: A class hierarchy has more than 7"
        in after[PLUGIN_CONTEXT_PATH]
    )
    assert "typescript: A class hierarchy" in after[PLUGIN_CONTEXT_PATH]
    assert (
        "more than 7 levels of inheritance" in after[".claude/rules/python.md"]
    )


def test_the_nesting_rule_reads_alike_in_all_four_documents() -> None:
    entry = SHIPPED.general.smells[NESTING]
    assert isinstance(entry, ActiveSmell)
    for path in (CHECKLIST_PATH, NESTING_PAGE, SMELL_INDEX_PATH):
        assert neutral_sentence(entry.rule) in read_text(path)
    for name, language in SHIPPED.languages.items():
        rendered = sentence_with_values(
            entry.rule, language.parameters[NESTING]
        )
        assert rendered in read_text(f".claude/rules/{name}.md")


@pytest.mark.parametrize(
    ("fragment", "accepted"),
    [
        (f"# Title\n\n{REGISTRY_MARKER}\n", True),
        ("# Title\n", False),
        (f"{REGISTRY_MARKER}\n{REGISTRY_MARKER}\n", False),
    ],
)
def test_a_fragment_holds_the_marker_exactly_once(
    fragment: str, accepted: bool
) -> None:
    if accepted:
        assert spliced(fragment, "rows", "a.md") == fragment.replace(
            REGISTRY_MARKER, "rows"
        )
        return
    with pytest.raises(ValueError, match="must hold it once"):
        spliced(fragment, "rows", "a.md")


# --- The smell pages ------------------------------------------------

# Prose never opens a heading or spells the marker.
prose_text = st.text(
    alphabet=st.characters(exclude_characters="<#", exclude_categories=["Cs"]),
    min_size=1,
    max_size=40,
).filter(str.strip)


def smell_pages_with_prose(prose: dict[SmellId, str]) -> dict[SmellId, str]:
    """The shipped smell pages, generated with these prose files."""
    return dict(smell_pages(SHIPPED.general, SHIPPED.languages, prose))


@PROPERTY_SETTINGS
@given(text=prose_text, smell_id=st.sampled_from(list(SHIPPED.general.smells)))
def test_a_prose_file_lands_on_its_smell_page(
    text: str, smell_id: SmellId
) -> None:
    prose = {**SHIPPED.smell_prose, smell_id: text}
    pages = smell_pages_with_prose(prose)
    assert pages[smell_id].endswith(text.strip("\n") + "\n")


def test_every_smell_page_is_headed_by_the_registry_name() -> None:
    smells = SHIPPED.general.smells
    headings = {
        **{
            smell_id: f"{smell_id}: {entry.name}"
            for smell_id, entry in smells.items()
            if isinstance(entry, ActiveSmell)
        },
        **{
            smell_id: f"{smell_id}: retired"
            for smell_id, entry in smells.items()
            if not isinstance(entry, ActiveSmell)
        },
    }
    assert len(headings) == len(smells)
    for smell_id, heading in headings.items():
        page = read_text(f"docs/smells/{smell_id}.md")
        assert f"\n# {heading}\n" in page


# A prose file whose smell the registry never holds.
ORPHAN_SMELL = fake_smell_id("M9")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("remove", "rules/taxonomy/ has no SMELL-H3_prose.md"),
        ("add", f"rules/taxonomy/{ORPHAN_SMELL}_prose.md belongs to no entry"),
    ],
)
def test_a_prose_file_mismatch_is_rejected(change: str, message: str) -> None:
    prose = dict(SHIPPED.smell_prose)
    if change == "remove":
        del prose[SmellId("SMELL-H3")]
    else:
        prose[SmellId(ORPHAN_SMELL)] = "Orphaned."
    with pytest.raises(ValueError, match=message):
        smell_pages_with_prose(prose)


def hand_written_markdown() -> dict[str, str]:
    """Every Markdown file a person maintains that may link to a smell
    page, keyed by its path.

    The root, .claude/ and docs/ are scanned rather than the whole tree,
    because a checkout keeps other branches' worktrees under
    .worktrees/. CHANGELOG.md is left out: release-please writes it from
    commit messages, and an entry that names a page as it was then is
    history, not a link to keep current."""
    paths = [
        *(
            path
            for path in REPOSITORY_ROOT.glob("*.md")
            if path.name != "CHANGELOG.md"
        ),
        *(REPOSITORY_ROOT / ".claude").rglob("*.md"),
        *(REPOSITORY_ROOT / "docs").rglob("*.md"),
    ]
    return {
        path.relative_to(REPOSITORY_ROOT).as_posix(): path.read_text(
            encoding="utf-8"
        )
        for path in paths
    }


SMELL_PAGE_NAME = re.compile(r"SMELL-[CHM][0-9]+\.md")
ANCHOR_SEPARATOR = "#"


def smell_page_href(href: str) -> tuple[str | None, str] | None:
    """The smell page and the anchor one link target names, or None
    when it names no smell page.

    The page is None when the target names only an anchor."""
    target, _, anchor = href.partition(ANCHOR_SEPARATOR)
    if not target:
        return (None, anchor) if anchor else None
    if SMELL_PAGE_NAME.fullmatch(posixpath.basename(target)) is None:
        return None
    return target, anchor


def link_target(target: str | None, path: str) -> str | None:
    """The document one link in ``path`` reaches, resolved from its
    directory.

    A link that names no file reaches the page it sits on, which is
    checked only on a smell page: elsewhere it names no smell."""
    if target is not None:
        directory = posixpath.dirname(path)
        return posixpath.normpath(posixpath.join(directory, target))
    if path.startswith("docs/smells/"):
        return path
    return None


def smell_page_links(text: str, path: str) -> set[tuple[str, str]]:
    """The smell page and anchor each link in one document reaches.

    An anchor is empty when the link names none. Code shows a link
    without making one, as an example of what not to write does, and
    the renderer makes no link inside code."""
    hrefs = (link.get("href", "") for link in rendered_tree(text).iter("a"))
    named = [found for found in map(smell_page_href, hrefs) if found]
    reached = ((link_target(target, path), anchor) for target, anchor in named)
    return {
        (target, anchor) for target, anchor in reached if target is not None
    }


def page_anchors(text: str) -> set[str]:
    """The anchor of every heading on one page."""
    return {
        heading_anchor(visible_text(heading))
        for heading in headings(rendered_tree(text))
    }


def test_every_link_to_a_smell_page_reaches_the_page_and_its_heading() -> None:
    # The generated documents replace their files on disk, so a stale
    # link in the prose they splice in is caught before regeneration.
    documents = {**hand_written_markdown(), **texts_by_path(SHIPPED)}
    links = {
        (path, link)
        for path, text in documents.items()
        for link in smell_page_links(text, path)
    }
    unreached = {
        (path, target, anchor)
        for path, (target, anchor) in links
        if target not in documents
        or (anchor and anchor not in page_anchors(documents[target]))
    }
    linking_paths = {path for path, _ in links}
    assert ".claude/rules/typescript.md" in linking_paths
    assert "docs/transformations/T1.md" in linking_paths
    assert "docs/smells/SMELL-H2.md" in linking_paths
    assert unreached == set()


def test_nothing_links_to_a_single_taxonomy_page() -> None:
    documents = {**hand_written_markdown(), **texts_by_path(SHIPPED)}
    assert [
        path for path, text in documents.items() if "smell-taxonomy.md" in text
    ] == []


def test_the_link_scan_leaves_out_only_the_changelog_at_the_root() -> None:
    # The checked-in CHANGELOG.md names no retired page until a release
    # adds one, so the scans above pass without the exclusion.
    scanned = hand_written_markdown()
    assert "CHANGELOG.md" not in scanned
    assert "README.md" in scanned
    if (REPOSITORY_ROOT / "CONTRIBUTING.md").is_file():
        assert "CONTRIBUTING.md" in scanned


def test_a_document_is_named_by_its_path_from_the_root() -> None:
    paths = [document.path for document in generated_documents(SHIPPED)]
    smells = [
        f"docs/smells/{smell_id}.md" for smell_id in SHIPPED.general.smells
    ]
    pages = [
        f"docs/transformations/{transformation_id}.md"
        for transformation_id in SHIPPED.general.transformations
    ]
    assert paths == [
        CHECKLIST_PATH,
        PLUGIN_CONTEXT_PATH,
        "skills/coding-guideline/SKILL.md",
        QUALITY_FIX_SKILL_PATH,
        QUALITY_FIX_POINTER_PATH,
        ".agents/skills/derive-prose-facts/SKILL.md",
        ".claude/skills/derive-prose-facts/SKILL.md",
        CHECKER_README_PATH,
        ".claude/rules/python.md",
        ".claude/rules/typescript.md",
        SMELL_INDEX_PATH,
        *smells,
        "docs/transformations/README.md",
        *pages,
    ]


@pytest.mark.parametrize(
    "path", [QUALITY_FIX_SKILL_PATH, QUALITY_FIX_POINTER_PATH]
)
def test_a_generated_skill_leaves_no_marker_unfilled(path: str) -> None:
    # The notice is the one HTML comment a generated skill keeps.
    documents = {
        document.path: document.text
        for document in generated_documents(SHIPPED)
    }
    assert documents[path].count("<!-- ") == 1


def test_the_checker_readme_leaves_no_marker_unfilled() -> None:
    # Besides the notice, the README keeps only the comments that mark
    # the blocks release-please rewrites.
    documents = {
        document.path: document.text
        for document in generated_documents(SHIPPED)
    }
    comments = re.findall(r"<!-- .*? -->", documents[CHECKER_README_PATH])
    assert [
        comment
        for comment in comments
        if comment != GENERATED_NOTICE
        and not comment.startswith("<!-- x-release-please-")
    ] == []


def test_every_json_example_in_the_checker_readme_parses() -> None:
    # A value filled into a JSON example must keep the example valid,
    # so a reader can paste it into a settings file as it is.
    documents = {
        document.path: document.text
        for document in generated_documents(SHIPPED)
    }
    blocks = re.findall(
        r"```json\n(.*?)```", documents[CHECKER_README_PATH], re.DOTALL
    )
    assert blocks
    for block in blocks:
        json.loads(block)


def test_the_skill_names_no_command_the_package_does_not_install() -> None:
    pyproject = '[project.scripts]\nlint = "other.module:main"\n'
    with pytest.raises(ValueError, match="no console script runs"):
        quality_fix_markers(pyproject)


def test_a_measured_row_links_only_the_languages_that_adopt_it() -> None:
    typescript = SHIPPED.languages["typescript"]
    without_inheritance = typescript._replace(
        required_rules=typescript.required_rules - {INHERITANCE}
    )
    languages = {**SHIPPED.languages, "typescript": without_inheritance}
    checklist = checklist_document(
        SHIPPED.general,
        languages,
        SHIPPED.checklist_fragment,
    )
    row = next(
        line for line in checklist.splitlines() if line.startswith("| [H5]")
    )
    assert "[python.md](python.md)" in row
    assert "typescript.md" not in row


MUTATION = SmellId("SMELL-C3")


def checklist_row_for(smell: str, languages: dict[str, LanguageFile]) -> str:
    """The checklist row of one short ID, generated from these
    languages."""
    checklist = checklist_document(
        SHIPPED.general,
        languages,
        SHIPPED.checklist_fragment,
    )
    return next(
        line
        for line in checklist.splitlines()
        if line.startswith(f"| [{smell}]")
    )


def test_a_qualitative_row_every_language_adopts_names_none() -> None:
    row = checklist_row_for("C3", dict(SHIPPED.languages))
    assert "Applies to:" not in row
    assert ".md](python.md)" not in row


def test_a_qualitative_row_one_language_leaves_out_names_the_adopters() -> (
    None
):
    typescript = SHIPPED.languages["typescript"]
    without_mutation = typescript._replace(
        required_rules=typescript.required_rules - {MUTATION}
    )
    languages = {**SHIPPED.languages, "typescript": without_mutation}
    row = checklist_row_for("C3", languages)
    assert "Applies to: [python.md](python.md)." in row
    assert "typescript.md" not in row


# --- The transformation pages ----------------------------------------

DECOMPOSITION = TransformationId("T1")
ORPHAN_TRANSFORMATION = fake_transformation_id("99")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("remove", "rules/transformations/ has no T1_prose.md"),
        (
            "add",
            f"rules/transformations/{ORPHAN_TRANSFORMATION}_prose.md"
            " belongs to no entry",
        ),
    ],
)
def test_a_transformation_prose_mismatch_is_rejected(
    change: str, message: str
) -> None:
    prose = dict(SHIPPED.transformation_prose)
    if change == "remove":
        del prose[DECOMPOSITION]
    else:
        prose[TransformationId(ORPHAN_TRANSFORMATION)] = "Orphaned."
    with pytest.raises(ValueError, match=message):
        transformation_pages(SHIPPED.general, prose)


def see_smell_ids(page: str) -> list[str]:
    """The smell IDs one page's ``**See smell:**`` paragraph links."""
    paragraph = next(
        (line for line in page.splitlines() if line.startswith("**See ")),
        "",
    )
    return re.findall(r"\[(SMELL-[CHM][0-9]+)\]", paragraph)


def test_a_page_links_every_smell_whose_fix_names_it() -> None:
    # The oracle is fix_ref as the registry file states it, read
    # without the generator.
    pages = transformation_pages(SHIPPED.general, SHIPPED.transformation_prose)
    expected = {
        transformation_id: [
            smell_id
            for smell_id, entry in SHIPPED.general.smells.items()
            if isinstance(entry, ActiveSmell)
            and transformation_id in entry.fix_ref
        ]
        for transformation_id in SHIPPED.general.transformations
    }
    assert {
        transformation_id: see_smell_ids(page)
        for transformation_id, page in pages.items()
    } == expected


def test_a_page_no_fix_names_says_no_rule_calls_for_it() -> None:
    smells = {
        smell_id: (
            entry._replace(fix_ref=())
            if isinstance(entry, ActiveSmell)
            else entry
        )
        for smell_id, entry in SHIPPED.general.smells.items()
    }
    general = SHIPPED.general._replace(smells=smells)
    pages = transformation_pages(general, SHIPPED.transformation_prose)
    assert all(
        "**See smell:** none; no active rule calls for this transformation."
        in page
        for page in pages.values()
    )
    assert all(see_smell_ids(page) == [] for page in pages.values())


@PROPERTY_SETTINGS
@given(
    text=prose_text,
    transformation_id=st.sampled_from(list(SHIPPED.general.transformations)),
)
def test_a_prose_file_lands_on_its_own_page(
    text: str, transformation_id: TransformationId
) -> None:
    prose = {**SHIPPED.transformation_prose, transformation_id: text}
    pages = transformation_pages(SHIPPED.general, prose)
    assert pages[transformation_id].endswith(text.strip("\n") + "\n")
