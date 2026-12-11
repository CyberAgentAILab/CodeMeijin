"""Render the plugin's session context and skill from validated rule
data."""

import posixpath
from collections.abc import Mapping, Sequence
from functools import reduce

from python_quality_analysis.language_derivation import (
    LANGUAGE_FILE_KEYS,
    LanguageFile,
    active_smells_of,
    sentence_with_values,
)
from python_quality_analysis.registry_files import (
    PYTHON_LANGUAGE_FILE_NAME,
    shipped_file_source,
)
from python_quality_analysis.rule_registry import (
    ActiveSmell,
    GeneralLayer,
    severity_of,
)
from rule_documents.document_assembly import (
    GENERATED_NOTICE,
    REGISTRY_MARKER,
    spliced,
)

SMELL_DIRECTORY_MARKER = "<!-- smell-directory -->"
CHECKLIST_PATH_MARKER = "<!-- checklist-path -->"
GENERATED_NOTICE_MARKER = "<!-- generated-notice -->"
PLUGIN_INSTRUCTION_MARKER = "<!-- plugin-instruction -->"
PLUGIN_ROOT_MARKER = "<!-- plugin-root -->"
SMELL_INDEX_PATH_MARKER = "<!-- smell-index-path -->"
SMELL_PAGE_MARKER = "<!-- smell-page -->"
QUALITY_FIX_FRONTMATTER_MARKER = "<!-- quality-fix-frontmatter -->"
PYTHON_REGISTRY_PATH_MARKER = "<!-- python-registry-path -->"
CHECKED_RULES_KEY_MARKER = "<!-- checked-rules-key -->"
QUALITY_FIX_SKILL_NAME_MARKER = "<!-- quality-fix-skill-name -->"
PLUGIN_CONTEXT_FRAGMENT = "plugin_context_prose.md"
CODING_GUIDELINE_SKILL_FRAGMENT = "coding_guideline_skill_prose.md"
QUALITY_FIX_POINTER_FRAGMENT = "quality_fix_pointer_prose.md"
SKILL_NAME_FIELD = "name: "
FRONTMATTER_DELIMITER = "---\n"
# The skill sits in skills/<name>/, two levels below the plugin root.
SKILL_TO_PLUGIN_ROOT = "../../"


def session_rule(
    entry: ActiveSmell, languages: Mapping[str, LanguageFile]
) -> str:
    """Render a rule's trigger for the languages that adopt it."""
    variants = [
        (
            name,
            sentence_with_values(
                entry.rule, language.parameters.get(entry.smell_id, {})
            ),
        )
        for name, language in languages.items()
        if entry.smell_id in language.required_rules
    ]
    sentences = {sentence for _, sentence in variants}
    if len(variants) == len(languages) and len(sentences) == 1:
        trigger = variants[0][1]
    else:
        trigger = " ".join(
            f"{name}: {sentence}" for name, sentence in variants
        )
    label = f"{entry.smell_id} [{severity_of(entry.smell_id)}] {entry.name}"
    return f"{label}: {trigger}"


def session_context(
    general: GeneralLayer, languages: Mapping[str, LanguageFile], fragment: str
) -> str:
    """Render the session context from the registry and its prose."""
    lines = [
        session_rule(entry, languages)
        for entry in active_smells_of(general).values()
    ]
    return spliced(
        fragment,
        "\n".join(lines),
        shipped_file_source(PLUGIN_CONTEXT_FRAGMENT),
    )


def with_markers_filled(
    fragment: str, texts: Mapping[str, str], source: str
) -> str:
    """Return the fragment with each marker replaced by its text.

    The prose names a fact another file owns, such as a guideline
    file's path, through a marker, so a change to the fact changes one
    constant in the generator instead of a sentence nobody checks.

    Example:
        >>> texts = {"<!-- a -->": "x.md"}
        >>> with_markers_filled("Read <!-- a -->.", texts, "f.md")
        'Read x.md.'
        >>> with_markers_filled("Read x.md.", texts, "f.md")
        Traceback (most recent call last):
        ValueError: f.md: does not hold the marker <!-- a -->
    """
    missing = [marker for marker in texts if marker not in fragment]
    if missing:
        raise ValueError(f"{source}: does not hold the marker {missing[0]}")
    return reduce(
        lambda text, marker: text.replace(marker, texts[marker]),
        texts,
        fragment,
    )


def language_file_key(name: str) -> str:
    """Return the name of a member a language file holds.

    Example:
        >>> language_file_key("checked_rules")
        'checked_rules'
        >>> language_file_key("checked")
        Traceback (most recent call last):
        ValueError: a language file holds no member checked
    """
    if name not in LANGUAGE_FILE_KEYS:
        raise ValueError(f"a language file holds no member {name}")
    return name


def registry_fact_markers() -> Mapping[str, str]:
    """Return the markers a skill fills with facts the registry owns.

    Both skills tell an agent which rules the checker detects, so both
    name the Python language file and its member from here.

    Example:
        >>> registry_fact_markers()[PYTHON_REGISTRY_PATH_MARKER]
        'rules/python.json'
    """
    return {
        PYTHON_REGISTRY_PATH_MARKER: shipped_file_source(
            PYTHON_LANGUAGE_FILE_NAME
        ),
        CHECKED_RULES_KEY_MARKER: language_file_key("checked_rules"),
    }


def plugin_instruction(session_fragment: str) -> str:
    """Return the instruction the session fragment states before its
    rule list.

    The session text and the skill give an agent the same instruction,
    so the skill reads it from the session fragment instead of
    repeating it.

    Example:
        >>> plugin_instruction("Read x.md.\\n\\n<!-- registry -->\\n")
        'Read x.md.'
    """
    return session_fragment.partition(REGISTRY_MARKER)[0].strip()


def language_document_links(language_paths: Sequence[str]) -> str:
    """Return one Markdown link per language document, from the skill.

    Example:
        >>> language_document_links([".claude/rules/python.md"])
        '[python.md](../../.claude/rules/python.md)'
    """
    return " or ".join(
        f"[{posixpath.basename(path)}]({SKILL_TO_PLUGIN_ROOT}{path})"
        for path in language_paths
    )


def coding_guideline_skill(
    session_fragment: str,
    language_paths: Sequence[str],
    fragment: str,
    quality_fix_name: str,
) -> str:
    """Render the coding-guideline skill from its prose and the
    registry.

    ``session_fragment`` is the session prose with its paths filled in.
    ``quality_fix_name`` is the name the quality-fix skill declares.
    """
    source = shipped_file_source(CODING_GUIDELINE_SKILL_FRAGMENT)
    filled = with_markers_filled(
        fragment,
        {
            **registry_fact_markers(),
            GENERATED_NOTICE_MARKER: GENERATED_NOTICE,
            PLUGIN_INSTRUCTION_MARKER: plugin_instruction(session_fragment),
            PLUGIN_ROOT_MARKER: SKILL_TO_PLUGIN_ROOT.rstrip("/"),
            QUALITY_FIX_SKILL_NAME_MARKER: quality_fix_name,
        },
        source,
    )
    return spliced(filled, language_document_links(language_paths), source)


def frontmatter_block(document: str) -> str:
    """Return the frontmatter a document opens with, delimiters
    included.

    Example:
        >>> frontmatter_block("---\\nname: a\\n---\\n\\nBody.\\n")
        '---\\nname: a\\n---\\n'
        >>> frontmatter_block("Body.\\n")
        Traceback (most recent call last):
        ValueError: the document opens with no frontmatter
    """
    if not document.startswith(FRONTMATTER_DELIMITER):
        raise ValueError("the document opens with no frontmatter")
    start = len(FRONTMATTER_DELIMITER)
    closing = document.index(FRONTMATTER_DELIMITER, start) + start
    return document[:closing]


def skill_name(skill_text: str) -> str:
    """Return the name a skill declares in its frontmatter.

    Example:
        >>> skill_name("---\\nname: lint\\n---\\n\\nBody.\\n")
        'lint'
        >>> skill_name("---\\ntitle: lint\\n---\\n")
        Traceback (most recent call last):
        ValueError: the frontmatter declares no name
    """
    names = [
        line.removeprefix(SKILL_NAME_FIELD)
        for line in frontmatter_block(skill_text).splitlines()
        if line.startswith(SKILL_NAME_FIELD)
    ]
    if not names:
        raise ValueError("the frontmatter declares no name")
    return names[0]


def quality_fix_pointer_skill(pointer_fragment: str, skill_text: str) -> str:
    """Render the repository's quality-fix skill, which points at the
    packaged one.

    ``skill_text`` is the packaged skill as generated, so the pointer
    shows its frontmatter with every marker filled, and an agent sees
    one skill whichever copy it loads."""
    return with_markers_filled(
        pointer_fragment,
        {
            QUALITY_FIX_FRONTMATTER_MARKER: frontmatter_block(skill_text),
            GENERATED_NOTICE_MARKER: GENERATED_NOTICE,
        },
        shipped_file_source(QUALITY_FIX_POINTER_FRAGMENT),
    )
