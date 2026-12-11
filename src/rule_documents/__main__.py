"""Write the documents the rule registry generates, or check them.

``uv run python -m rule_documents`` rewrites every generated document
from ``rules/``. ``uv run python -m rule_documents --check`` writes
nothing: it names each document that differs from what ``rules/``
generates, and exits 1 if there is one."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import tyro

from python_quality_analysis.language_derivation import (
    LanguageFile,
    reject_an_unadopted_smell,
)
from python_quality_analysis.registry_files import (
    GENERAL_LAYER_FILE_NAME,
    PYTHON_LANGUAGE_FILE_NAME,
    REPOSITORY_ROOT,
    language_file_from_path,
    registry_directory,
    shipped_file_source,
)
from python_quality_analysis.rule_registry import (
    GeneralLayer,
    SmellId,
    TransformationId,
    general_layer_from_json_text,
    reject_a_rule_naming_a_language,
)
from python_quality_analysis.transformation_pages import (
    TRANSFORMATION_DIRECTORY,
    transformation_page_name,
)
from rule_documents.checker_facts import (
    checker_readme_markers,
    post_tool_use_hook_member,
    quality_fix_markers,
)
from rule_documents.document_assembly import (
    CHECKLIST_FRAGMENT,
    GENERATED_NOTICE,
    LANGUAGE_HEADER,
    PROSE_SUFFIX,
    REGISTRY_MARKER,
    SMELL_INDEX_FRAGMENT,
    SMELL_SECTION_DIRECTORY,
    TRANSFORMATION_INDEX_FRAGMENT,
    TRANSFORMATION_SECTION_DIRECTORY,
    checklist_document,
    language_document,
    smell_index,
    smell_pages,
    transformation_index,
    transformation_pages,
)
from rule_documents.fix_links import reject_a_fix_rendering_a_link
from rule_documents.plugin_context import (
    CHECKLIST_PATH_MARKER,
    CODING_GUIDELINE_SKILL_FRAGMENT,
    GENERATED_NOTICE_MARKER,
    PLUGIN_CONTEXT_FRAGMENT,
    PLUGIN_ROOT_MARKER,
    QUALITY_FIX_POINTER_FRAGMENT,
    QUALITY_FIX_SKILL_NAME_MARKER,
    SKILL_TO_PLUGIN_ROOT,
    SMELL_DIRECTORY_MARKER,
    SMELL_INDEX_PATH_MARKER,
    SMELL_PAGE_MARKER,
    coding_guideline_skill,
    language_file_key,
    quality_fix_pointer_skill,
    registry_fact_markers,
    session_context,
    skill_name,
    with_markers_filled,
)
from rule_documents.rule_rendering import smell_page_name

RULES_DOCUMENT_DIRECTORY = ".claude/rules"
CHECKLIST_PATH = f"{RULES_DOCUMENT_DIRECTORY}/quality-checklist.md"
SMELL_DIRECTORY = "docs/smells"
SMELL_INDEX_PATH = f"{SMELL_DIRECTORY}/README.md"
PLUGIN_CONTEXT_PATH = "hooks/checklist.txt"
CODING_GUIDELINE_SKILL_PATH = "skills/coding-guideline/SKILL.md"
QUALITY_FIX_SKILL_PATH = "skills/quality-fix/SKILL.md"
QUALITY_FIX_SKILL_FRAGMENT = "quality_fix_skill_prose.md"
QUALITY_FIX_POINTER_PATH = ".claude/skills/quality-fix/SKILL.md"
# Codex reads a repository's skills from .agents/skills/ and Claude Code
# from .claude/skills/, and neither reads the other's. A skill for
# developing this repository is written once in rules/ and generated
# into both, so the two agents follow the same text.
DEVELOPMENT_SKILL_DIRECTORIES = (".agents/skills", ".claude/skills")
DERIVE_PROSE_FACTS_SKILL_NAME = "derive-prose-facts"
DERIVE_PROSE_FACTS_SKILL_FRAGMENT = "derive_prose_facts_skill_prose.md"
PYPROJECT_PATH = "pyproject.toml"
CHECKER_README_PATH = "src/python_quality_analysis/README.md"
CHECKER_README_FRAGMENT = "checker_readme_prose.md"
CHECKER_README_TO_ROOT = "../../"
PLUGIN_HOOKS_PATH = "hooks/hooks.json"
TRANSFORMATION_INDEX_PATH = f"{TRANSFORMATION_DIRECTORY}/README.md"
# Every place the generator writes a document that holds the notice. A
# file here that holds the notice, but that rules/ no longer generates,
# is an orphan to remove; a hand-written file holds no notice.
GENERATED_PATTERNS = (
    f"{RULES_DOCUMENT_DIRECTORY}/*.md",
    f"{SMELL_DIRECTORY}/*.md",
    f"{TRANSFORMATION_DIRECTORY}/*.md",
    "skills/*/SKILL.md",
    *(
        f"{directory}/*/SKILL.md"
        for directory in DEVELOPMENT_SKILL_DIRECTORIES
    ),
    CHECKER_README_PATH,
)
REGENERATE_COMMAND = "uv run python -m rule_documents"


@dataclass(frozen=True)
class GeneratorSettings:
    """Write every document generated from ``rules/``, or check them."""

    check: bool = False
    """Write nothing; name each document that differs, and exit 1 if
    any."""


class RegistryInputs(NamedTuple):
    """Everything under ``rules/`` a document reads."""

    general: GeneralLayer
    languages: Mapping[str, LanguageFile]
    checklist_fragment: str
    plugin_context_fragment: str
    coding_guideline_skill_fragment: str
    quality_fix_skill_fragment: str
    quality_fix_pointer_fragment: str
    derive_prose_facts_skill_fragment: str
    checker_readme_fragment: str
    plugin_hooks_text: str
    pyproject_text: str
    language_fragments: Mapping[str, str]
    smell_index_fragment: str
    smell_prose: Mapping[SmellId, str]
    transformation_index_fragment: str
    transformation_prose: Mapping[TransformationId, str]


class GeneratedDocument(NamedTuple):
    """One document's path, relative to the root, and its generated
    text."""

    path: str
    text: str


def read_text(relative_path: str) -> str:
    """Return the text of one file under the repository root."""
    return (REPOSITORY_ROOT / relative_path).read_text(encoding="utf-8")


def language_names() -> list[str]:
    """Return every language the registry holds a file for, in order.

    The set of languages is the set of language files, so no list of
    them is written anywhere else."""
    return sorted(
        path.stem
        for path in registry_directory().glob("*.json")
        if path.name != GENERAL_LAYER_FILE_NAME
    )


def language_fragment(name: str) -> str:
    """Return a language's prose fragment; a language without one has
    none.

    Example:
        >>> "<!-- registry -->" in language_fragment("python")
        True
    """
    path = registry_directory() / f"{name}{PROSE_SUFFIX}"
    if not path.is_file():
        return f"{REGISTRY_MARKER}\n"
    return path.read_text(encoding="utf-8")


def prose_by_stem(directory_name: str) -> Mapping[str, str]:
    """Return every prose file in one registry subdirectory, by stem.

    Every file is returned, so a document can reject a file that belongs
    to no entry instead of leaving it unread."""
    directory = registry_directory() / directory_name
    return {
        path.name.removesuffix(PROSE_SUFFIX): path.read_text(encoding="utf-8")
        for path in sorted(directory.glob(f"*{PROSE_SUFFIX}"))
    }


def smell_prose() -> Mapping[SmellId, str]:
    """Return every prose file under ``rules/taxonomy/``, by smell
    ID."""
    prose = prose_by_stem(SMELL_SECTION_DIRECTORY)
    return {SmellId(stem): text for stem, text in prose.items()}


def transformation_prose() -> Mapping[TransformationId, str]:
    """Return every prose file under ``rules/transformations/``, by
    ID."""
    prose = prose_by_stem(TRANSFORMATION_SECTION_DIRECTORY)
    return {TransformationId(stem): text for stem, text in prose.items()}


def registry_inputs() -> RegistryInputs:
    """Return the registry and every prose file beside it, as read."""
    general_source = shipped_file_source(GENERAL_LAYER_FILE_NAME)
    general = general_layer_from_json_text(
        (registry_directory() / GENERAL_LAYER_FILE_NAME).read_text(
            encoding="utf-8"
        ),
        general_source,
    )
    names = language_names()
    languages = {
        name: language_file_from_path(
            registry_directory() / f"{name}.json",
            shipped_file_source(f"{name}.json"),
            general,
        )
        for name in names
    }
    # The two laws over every language at once: the per-file loader
    # cannot see them, and a registry that breaks one must generate
    # nothing. The link check needs a Markdown renderer, which the
    # installed checker does not ship, and only a rendering can hold a
    # link.
    reject_an_unadopted_smell(general, languages.values(), general_source)
    reject_a_rule_naming_a_language(general, names, general_source)
    reject_a_fix_rendering_a_link(general, general_source)
    fragments = {name: language_fragment(name) for name in names}
    directory = registry_directory()
    return RegistryInputs(
        general,
        languages,
        (directory / CHECKLIST_FRAGMENT).read_text(encoding="utf-8"),
        (directory / PLUGIN_CONTEXT_FRAGMENT).read_text(encoding="utf-8"),
        (directory / CODING_GUIDELINE_SKILL_FRAGMENT).read_text(
            encoding="utf-8"
        ),
        (directory / QUALITY_FIX_SKILL_FRAGMENT).read_text(encoding="utf-8"),
        (directory / QUALITY_FIX_POINTER_FRAGMENT).read_text(encoding="utf-8"),
        (directory / DERIVE_PROSE_FACTS_SKILL_FRAGMENT).read_text(
            encoding="utf-8"
        ),
        (directory / CHECKER_README_FRAGMENT).read_text(encoding="utf-8"),
        read_text(PLUGIN_HOOKS_PATH),
        read_text(PYPROJECT_PATH),
        fragments,
        (directory / SMELL_INDEX_FRAGMENT).read_text(encoding="utf-8"),
        smell_prose(),
        (directory / TRANSFORMATION_INDEX_FRAGMENT).read_text(
            encoding="utf-8"
        ),
        transformation_prose(),
    )


def quality_fix_skill(fragment: str, pyproject_text: str) -> str:
    """Return ``skills/quality-fix/SKILL.md`` from its prose and the
    checker.

    The skill names the checker's command, flags, report key, record
    fields and exit statuses through markers, so a change to the
    checker reaches the skill on the next run."""
    markers = {
        **quality_fix_markers(pyproject_text),
        **registry_fact_markers(),
        GENERATED_NOTICE_MARKER: GENERATED_NOTICE,
        PLUGIN_ROOT_MARKER: SKILL_TO_PLUGIN_ROOT.rstrip("/"),
        CHECKLIST_PATH_MARKER: CHECKLIST_PATH,
        SMELL_DIRECTORY_MARKER: SMELL_DIRECTORY,
        SMELL_INDEX_PATH_MARKER: SMELL_INDEX_PATH,
        SMELL_PAGE_MARKER: smell_page_name(SmellId("<smell_id>")),
    }
    return with_markers_filled(
        fragment, markers, shipped_file_source(QUALITY_FIX_SKILL_FRAGMENT)
    )


def development_skill_documents(
    name: str, fragment: str, fragment_name: str
) -> list[GeneratedDocument]:
    """Return one copy of a development skill per agent's directory.

    Example:
        >>> fragment = "<!-- generated-notice -->\\n"
        >>> documents = development_skill_documents(
        ...     "a", fragment, "a_skill_prose.md")
        >>> [document.path for document in documents]
        ['.agents/skills/a/SKILL.md', '.claude/skills/a/SKILL.md']
    """
    text = with_markers_filled(
        fragment,
        {GENERATED_NOTICE_MARKER: GENERATED_NOTICE},
        shipped_file_source(fragment_name),
    )
    return [
        GeneratedDocument(f"{directory}/{name}/SKILL.md", text)
        for directory in DEVELOPMENT_SKILL_DIRECTORIES
    ]


def checker_readme(inputs: RegistryInputs, quality_fix_text: str) -> str:
    """Return the checker README from its prose and the checker.

    The README names the checker's commands, flags, report fields, exit
    statuses and release version, the registry's keys, the hook
    settings and the quality-fix skill through markers, so a change to
    any of them reaches the README on the next run."""
    python_document = Path(PYTHON_LANGUAGE_FILE_NAME).with_suffix(".md")
    markers = {
        **checker_readme_markers(inputs.pyproject_text),
        **registry_fact_markers(),
        GENERATED_NOTICE_MARKER: GENERATED_NOTICE,
        "<!-- parameters-key -->": language_file_key("parameters"),
        "<!-- checked-by-header -->": LANGUAGE_HEADER[-1],
        "<!-- python-rules-document -->": (
            f"{RULES_DOCUMENT_DIRECTORY}/{python_document}"
        ),
        QUALITY_FIX_SKILL_NAME_MARKER: skill_name(quality_fix_text),
        "<!-- quality-fix-skill-file -->": QUALITY_FIX_SKILL_PATH,
        "<!-- quality-fix-skill-link -->": (
            f"{CHECKER_README_TO_ROOT}{QUALITY_FIX_SKILL_PATH}"
        ),
        # The matcher is a regular expression placed in a JSON example,
        # so it is written as a JSON string: a backslash in it would
        # otherwise break the example or change what it matches.
        "<!-- hook-matcher -->": json.dumps(
            post_tool_use_hook_member(inputs.plugin_hooks_text, "matcher")
        ),
        "<!-- hook-timeout -->": post_tool_use_hook_member(
            inputs.plugin_hooks_text, "timeout"
        ),
    }
    return with_markers_filled(
        inputs.checker_readme_fragment,
        markers,
        shipped_file_source(CHECKER_README_FRAGMENT),
    )


def generated_documents(inputs: RegistryInputs) -> list[GeneratedDocument]:
    """Return every document the registry generates, with its text."""
    checklist = checklist_document(
        inputs.general, inputs.languages, inputs.checklist_fragment
    )
    session_fragment = with_markers_filled(
        inputs.plugin_context_fragment,
        {
            SMELL_DIRECTORY_MARKER: SMELL_DIRECTORY,
            SMELL_PAGE_MARKER: smell_page_name(SmellId("SMELL-<ID>")),
            CHECKLIST_PATH_MARKER: CHECKLIST_PATH,
        },
        shipped_file_source(PLUGIN_CONTEXT_FRAGMENT),
    )
    quality_fix_text = quality_fix_skill(
        inputs.quality_fix_skill_fragment, inputs.pyproject_text
    )
    language_documents = [
        GeneratedDocument(
            f"{RULES_DOCUMENT_DIRECTORY}/{name}.md",
            language_document(
                name, inputs.general, language, inputs.language_fragments[name]
            ),
        )
        for name, language in inputs.languages.items()
    ]
    smells = smell_pages(inputs.general, inputs.languages, inputs.smell_prose)
    smell_documents = [
        GeneratedDocument(f"{SMELL_DIRECTORY}/{smell_page_name(named)}", page)
        for named, page in smells.items()
    ]
    pages = transformation_pages(inputs.general, inputs.transformation_prose)
    page_documents = [
        GeneratedDocument(
            f"{TRANSFORMATION_DIRECTORY}/{transformation_page_name(named)}",
            page,
        )
        for named, page in pages.items()
    ]
    return [
        GeneratedDocument(CHECKLIST_PATH, checklist),
        GeneratedDocument(
            PLUGIN_CONTEXT_PATH,
            session_context(
                inputs.general, inputs.languages, session_fragment
            ),
        ),
        GeneratedDocument(
            CODING_GUIDELINE_SKILL_PATH,
            coding_guideline_skill(
                session_fragment,
                [document.path for document in language_documents],
                inputs.coding_guideline_skill_fragment,
                skill_name(quality_fix_text),
            ),
        ),
        GeneratedDocument(QUALITY_FIX_SKILL_PATH, quality_fix_text),
        GeneratedDocument(
            QUALITY_FIX_POINTER_PATH,
            quality_fix_pointer_skill(
                inputs.quality_fix_pointer_fragment, quality_fix_text
            ),
        ),
        *development_skill_documents(
            DERIVE_PROSE_FACTS_SKILL_NAME,
            inputs.derive_prose_facts_skill_fragment,
            DERIVE_PROSE_FACTS_SKILL_FRAGMENT,
        ),
        GeneratedDocument(
            CHECKER_README_PATH,
            checker_readme(inputs, quality_fix_text),
        ),
        *language_documents,
        GeneratedDocument(
            SMELL_INDEX_PATH,
            smell_index(inputs.general, inputs.smell_index_fragment),
        ),
        *smell_documents,
        GeneratedDocument(
            TRANSFORMATION_INDEX_PATH,
            transformation_index(
                inputs.general, inputs.transformation_index_fragment
            ),
        ),
        *page_documents,
    ]


def stale_documents(
    documents: Sequence[GeneratedDocument],
) -> list[GeneratedDocument]:
    """Return each document whose file differs from its generated
    text."""
    return [
        document
        for document in documents
        if not (REPOSITORY_ROOT / document.path).is_file()
        or read_text(document.path) != document.text
    ]


def orphaned_documents(documents: Sequence[GeneratedDocument]) -> list[str]:
    """Return each generated document that rules/ no longer generates.

    A language removed from rules/ leaves its document behind, and every
    session that edits that language's files would still load it. A
    smell or transformation removed from rules/ leaves its page behind,
    and a reader would still find a rule or a fix the registry no longer
    holds. A renamed skill leaves its old copy behind, and the plugin
    would still ship it.
    """
    generated = {document.path for document in documents}
    paths = [
        path.relative_to(REPOSITORY_ROOT).as_posix()
        for pattern in GENERATED_PATTERNS
        for path in REPOSITORY_ROOT.glob(pattern)
        if GENERATED_NOTICE in path.read_text(encoding="utf-8")
    ]
    return sorted(path for path in paths if path not in generated)


def report_stale_documents(documents: Sequence[GeneratedDocument]) -> int:
    """Name each stale or orphaned document, and the command that fixes
    it."""
    stale = [document.path for document in stale_documents(documents)]
    orphaned = orphaned_documents(documents)
    for path in stale:
        print(
            f"{path} differs from what rules/ generates."
            f" Edit rules/, then run `{REGENERATE_COMMAND}`.",
            file=sys.stderr,
        )
    for path in orphaned:
        print(
            f"{path} is generated, but rules/ no longer generates it."
            f" Run `{REGENERATE_COMMAND}` to remove it.",
            file=sys.stderr,
        )
    return 1 if stale or orphaned else 0


def write_documents(documents: Sequence[GeneratedDocument]) -> int:
    """Write every document, remove each orphan, and name each
    change."""
    for document in stale_documents(documents):
        target = REPOSITORY_ROOT / document.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document.text, encoding="utf-8")
        print(f"wrote {document.path}")
    for path in orphaned_documents(documents):
        (REPOSITORY_ROOT / path).unlink()
        print(f"removed {path}")
    return 0


def main() -> None:
    """Write or check the generated documents, as the settings say."""
    settings = tyro.cli(GeneratorSettings)
    documents = generated_documents(registry_inputs())
    if settings.check:
        sys.exit(report_stale_documents(documents))
    sys.exit(write_documents(documents))


if __name__ == "__main__":
    main()
