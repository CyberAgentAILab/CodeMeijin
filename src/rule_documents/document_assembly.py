"""The generated documents, assembled from the registry and its prose.

Every document is generated whole: a fragment under ``rules/`` holds its
prose, and the generated block replaces the fragment's one
``<!-- registry -->`` line. Each smell's page adds one prose file,
placed under the paragraphs generated for that smell, and each
transformation's page adds one prose file the same way, so no generated
document is read back as an input."""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence

from python_quality_analysis.language_derivation import (
    ConventionName,
    ConventionStatement,
    DerivedRule,
    LanguageFile,
    PathGlob,
    active_smells_of,
    derived_rules_of,
)
from python_quality_analysis.registry_files import (
    GENERAL_LAYER_FILE_NAME,
    shipped_file_source,
)
from python_quality_analysis.rule_registry import (
    ActiveSmell,
    GeneralLayer,
    SmellId,
    Transformation,
    TransformationId,
    severity_of,
)
from python_quality_analysis.transformation_pages import (
    transformation_heading,
    transformation_page_name,
)
from rule_documents.rule_rendering import (
    SEVERITY_HEADINGS,
    TableRow,
    adoption_clause,
    fix_text,
    neutral_sentence,
    neutral_trigger,
    rule_table,
    short_transformation_link,
    smell_link,
    smell_page_name,
    table_cell,
    threshold_clause,
)

REGISTRY_MARKER = "<!-- registry -->"
GENERATED_NOTICE = (
    "<!-- Generated from rules/ by `uv run python -m rule_documents`."
    " Edit rules/ and run that command; CI rejects an edit made here. -->"
)
# Both rules documents sit in .claude/rules/, two levels below the root.
RULES_DOCUMENT_TO_SMELLS = "../../docs/smells/"
RULES_DOCUMENT_TO_TRANSFORMATIONS = "../../docs/transformations/"
SMELLS_TO_TRANSFORMATIONS = "../transformations/"
TRANSFORMATIONS_TO_SMELLS = "../smells/"
# The smell index sits beside the pages it links.
SMELL_INDEX_TO_SMELLS = ""
PROSE_SUFFIX = "_prose.md"
CHECKLIST_FRAGMENT = "checklist_prose.md"
SMELL_INDEX_FRAGMENT = "taxonomy_prose.md"
SMELL_SECTION_DIRECTORY = "taxonomy"
TRANSFORMATION_INDEX_FRAGMENT = "transformations_prose.md"
TRANSFORMATION_SECTION_DIRECTORY = "transformations"
GENERAL_LAYER_PATH = shipped_file_source(GENERAL_LAYER_FILE_NAME)
SMELL_PROSE_DIRECTORY = shipped_file_source(f"{SMELL_SECTION_DIRECTORY}/")
SMELL_INDEX_FRAGMENT_PATH = shipped_file_source(SMELL_INDEX_FRAGMENT)
TRANSFORMATION_PROSE_DIRECTORY = shipped_file_source(
    f"{TRANSFORMATION_SECTION_DIRECTORY}/"
)
TRANSFORMATION_INDEX_FRAGMENT_PATH = shipped_file_source(
    TRANSFORMATION_INDEX_FRAGMENT
)
CHECKLIST_HEADER = ("ID", "Trigger", "Fix")
LANGUAGE_HEADER = ("ID", "Rule", "Fix", "Checked by")
SMELL_INDEX_HEADER = ("ID", "Smell", "Trigger", "Fixed by")
TRANSFORMATION_INDEX_HEADER = ("ID", "Transformation", "Trigger", "Fixes")

SEVERITY_LABEL = "**Severity:**"
TRIGGER_LABEL = "**Trigger:**"
THRESHOLD_LABEL = "**Threshold:**"
FIX_LABEL = "**How to fix:**"
APPLIES_TO_LABEL = "**Applies to:**"
SEE_SMELL_LABEL = "**See smell:**"
# A transformation no active smell names is still a rewrite worth
# knowing, so its page says why it lists no smell.
NO_SMELL_TEXT = "none; no active rule calls for this transformation."
EMPTY_CELL = "—"
# A retired smell states no rule, so its heading names its status.
RETIRED_HEADING_NAME = "retired"


# --- Pieces every document shares -------------------------------------


def smell_headings(general: GeneralLayer) -> Mapping[SmellId, str]:
    """Return each smell's page heading, by ID.

    The heading is built from the registry alone, so the page and the
    index row that names it are written from the same values.
    """
    retired = {
        smell_id: f"{smell_id}: {RETIRED_HEADING_NAME}"
        for smell_id in general.smells
    }
    active = {
        smell_id: f"{smell_id}: {entry.name}"
        for smell_id, entry in active_smells_of(general).items()
    }
    return {**retired, **active}


def spliced(fragment: str, block: str, source: str) -> str:
    """Return the fragment with its one marker line replaced by the
    block.

    Example:
        >>> fragment = "# Title\\n\\n<!-- registry -->\\n"
        >>> spliced(fragment, "rows", "a.md")
        '# Title\\n\\nrows\\n'
        >>> spliced("# Title\\n", "rows", "a.md")
        Traceback (most recent call last):
        ValueError: a.md: holds the line <!-- registry --> 0 times; \
it must hold it once
    """
    count = fragment.count(REGISTRY_MARKER)
    if count != 1:
        raise ValueError(
            f"{source}: holds the line {REGISTRY_MARKER} {count} times;"
            " it must hold it once"
        )
    return fragment.replace(REGISTRY_MARKER, block)


def frontmatter(paths: Sequence[PathGlob]) -> str:
    """Return the ``paths:`` frontmatter that scopes a rules document.

    Example:
        >>> print(frontmatter([PathGlob("**/*.py")]), end="")
        ---
        paths:
          - "**/*.py"
        ---
    """
    globs = "".join(f"  - {json.dumps(glob)}\n" for glob in paths)
    return f"---\npaths:\n{globs}---\n"


# --- The shared checklist ---------------------------------------------


def checklist_row(
    entry: ActiveSmell,
    transformations: Mapping[TransformationId, Transformation],
    adopters: Sequence[str],
    every_language: Sequence[str],
) -> TableRow:
    """Return one rule's row in the shared checklist."""
    fix = fix_text(
        neutral_sentence(entry.fix),
        entry.fix_ref,
        transformations,
        RULES_DOCUMENT_TO_TRANSFORMATIONS,
    )
    cells = (
        smell_link(entry.smell_id, RULES_DOCUMENT_TO_SMELLS),
        table_cell(neutral_trigger(entry, adopters, every_language)),
        table_cell(fix),
    )
    return TableRow(entry.smell_id, severity_of(entry.smell_id), cells)


def adopters_of(
    smell_id: SmellId, languages: Mapping[str, LanguageFile]
) -> list[str]:
    """Return the languages that adopt one rule, so hold its number.

    Example:
        >>> adopters_of(SmellId("SMELL-M3"), {})
        []
    """
    return [
        name
        for name, language in languages.items()
        if smell_id in language.required_rules
    ]


def checklist_document(
    general: GeneralLayer,
    languages: Mapping[str, LanguageFile],
    fragment: str,
) -> str:
    """Return ``.claude/rules/quality-checklist.md``, every language's
    rules.

    The rule set is every active smell, so a rule no language adopts
    would still be listed; the registry rejects such a rule before this
    runs. A row links only the languages that adopt it: a measured row
    because only their documents state its number, and any other row
    when a language leaves the rule out."""
    rows = [
        checklist_row(
            entry,
            general.transformations,
            adopters_of(smell_id, languages),
            list(languages),
        )
        for smell_id, entry in active_smells_of(general).items()
    ]
    table = rule_table(rows, CHECKLIST_HEADER)
    block = f"## Violation Checklist\n\n{table}"
    body = spliced(fragment, block, shipped_file_source(CHECKLIST_FRAGMENT))
    return f"{GENERATED_NOTICE}\n\n{body}"


# --- One language's rules document ------------------------------------


def language_row(
    rule: DerivedRule,
    transformations: Mapping[TransformationId, Transformation],
) -> TableRow:
    """Return one rule's row in one language's rules document."""
    fix = fix_text(
        rule.fix,
        rule.fix_ref,
        transformations,
        RULES_DOCUMENT_TO_TRANSFORMATIONS,
    )
    cells = (
        smell_link(rule.smell_id, RULES_DOCUMENT_TO_SMELLS),
        table_cell(rule.sentence),
        table_cell(fix),
        rule.enforcement,
    )
    return TableRow(rule.smell_id, rule.severity, cells)


def conventions_section(
    conventions: Mapping[ConventionName, ConventionStatement],
) -> str:
    """Return the conventions as a list, or nothing when there are none.

    Example:
        >>> print(conventions_section({"Imports": "absolute only"}))
        ## Conventions
        <BLANKLINE>
        - **Imports**: absolute only
        <BLANKLINE>
        <BLANKLINE>
    """
    if not conventions:
        return ""
    items = "\n".join(
        f"- **{name}**: {statement}" for name, statement in conventions.items()
    )
    return f"## Conventions\n\n{items}\n\n"


def language_document(
    language_name: str,
    general: GeneralLayer,
    language: LanguageFile,
    fragment: str,
) -> str:
    """Return ``.claude/rules/<language>.md``: its rules, with its
    numbers."""
    rows = [
        language_row(rule, general.transformations)
        for rule in derived_rules_of(general, language)
    ]
    table = rule_table(rows, LANGUAGE_HEADER)
    block = f"{conventions_section(language.conventions)}## Rules\n\n{table}"
    source = shipped_file_source(f"{language_name}{PROSE_SUFFIX}")
    body = spliced(fragment, block, source)
    return f"{frontmatter(language.paths)}\n{GENERATED_NOTICE}\n\n{body}"


# --- One page per smell ---------------------------------------------


def trigger_paragraphs(
    entry: ActiveSmell,
    adopted_as: Sequence[tuple[str, DerivedRule]],
    every_language: Sequence[str],
) -> str:
    """Return a smell page's trigger, with each language's values.

    A rule some languages leave out names the ones that adopt it, as
    the checklist does, because the heading names no language.

    Example:
        >>> entry = ActiveSmell(
        ...     SmellId("SMELL-M3"), "Drift", "A drift.", None, "", ()
        ... )
        >>> trigger_paragraphs(entry, [], [])
        '**Trigger:** A drift.'
        >>> rule = DerivedRule(
        ...     entry.smell_id, "MEDIUM", "", {}, "", (), "reviewer"
        ... )
        >>> trigger, applies_to = trigger_paragraphs(
        ...     entry, [("go", rule)], ["go", "c"]
        ... ).split("\\n\\n")
        >>> print(applies_to.removeprefix(APPLIES_TO_LABEL))
         `rules/go.json` adopts it, and a reviewer checks it.
    """
    trigger = f"{TRIGGER_LABEL} {neutral_sentence(entry.rule)}"
    if entry.quantity is not None:
        clauses = "; ".join(
            threshold_clause(name, rule) for name, rule in adopted_as
        )
        return f"{trigger}\n\n{THRESHOLD_LABEL} {clauses}."
    if len(adopted_as) == len(every_language):
        return trigger
    adopters = "; ".join(
        adoption_clause(name, rule) for name, rule in adopted_as
    )
    return f"{trigger}\n\n{APPLIES_TO_LABEL} {adopters}."


def fix_paragraph(
    entry: ActiveSmell,
    transformations: Mapping[TransformationId, Transformation],
) -> str:
    """Return a smell page's fix paragraph, linked to each fix's page.

    Example:
        >>> entry = ActiveSmell(
        ...     SmellId("SMELL-H3"), "Drift", "", None, "Rename.", ()
        ... )
        >>> fix_paragraph(entry, {})
        '**How to fix:** Rename.'
    """
    fix = fix_text(
        neutral_sentence(entry.fix),
        entry.fix_ref,
        transformations,
        SMELLS_TO_TRANSFORMATIONS,
    )
    return f"{FIX_LABEL} {fix}"


def adopting_languages(
    smell_id: SmellId,
    derived_by_language: Mapping[str, Sequence[DerivedRule]],
) -> list[tuple[str, DerivedRule]]:
    """Return each language that adopts one rule, with its derived
    rule."""
    return [
        (name, rule)
        for name, rules in derived_by_language.items()
        for rule in rules
        if rule.smell_id == smell_id
    ]


def severity_paragraph(smell_id: SmellId) -> str:
    """Return the paragraph naming a smell's severity and what it asks.

    A page stands alone, so it states the severity a heading over a
    group of smells would otherwise carry.

    Example:
        >>> severity_paragraph(SmellId("SMELL-H3"))
        '**Severity:** HIGH — Fix before merging.'
    """
    return f"{SEVERITY_LABEL} {SEVERITY_HEADINGS[severity_of(smell_id)]}."


def generated_paragraphs(
    general: GeneralLayer, languages: Mapping[str, LanguageFile]
) -> Mapping[SmellId, str]:
    """Return the generated paragraphs of every active smell's page.

    The fix sits beside the trigger, so a page's hand-written text
    follows every generated paragraph and comes from one file."""
    derived_by_language = {
        name: derived_rules_of(general, language)
        for name, language in languages.items()
    }
    return {
        smell_id: "\n\n".join(
            [
                severity_paragraph(smell_id),
                trigger_paragraphs(
                    entry,
                    adopting_languages(smell_id, derived_by_language),
                    list(languages),
                ),
                fix_paragraph(entry, general.transformations),
            ]
        )
        for smell_id, entry in active_smells_of(general).items()
    }


def smell_page(heading: str, generated: str, prose: str) -> str:
    """Return one smell's page: heading, generated text, then prose.

    Example:
        >>> page = smell_page("SMELL-C2: retired", "", "Gone.\\n")
        >>> print(page.removeprefix(GENERATED_NOTICE))
        <BLANKLINE>
        <BLANKLINE>
        # SMELL-C2: retired
        <BLANKLINE>
        Gone.
        <BLANKLINE>
    """
    parts = [GENERATED_NOTICE, f"# {heading}", generated, prose.strip("\n")]
    return "\n\n".join(part for part in parts if part) + "\n"


def reject_a_prose_file_mismatch(
    found: Collection[str], expected: Collection[str], directory: str
) -> None:
    """Reject an entry with no prose file, and a file for no entry.

    Example:
        >>> ids, directory = ["SMELL-C1"], "rules/x/"
        >>> reject_a_prose_file_mismatch(["SMELL-C1"], ids, directory)
        >>> reject_a_prose_file_mismatch([], ids, directory)
        Traceback (most recent call last):
        ValueError: rules/x/ has no SMELL-C1_prose.md; every entry \
in rules/quality_rules.json needs one
    """
    missing = sorted(set(expected) - set(found))
    orphaned = sorted(set(found) - set(expected))
    if missing:
        raise ValueError(
            f"{directory} has no {missing[0]}{PROSE_SUFFIX};"
            f" every entry in {GENERAL_LAYER_PATH} needs one"
        )
    if orphaned:
        raise ValueError(
            f"{directory}{orphaned[0]}{PROSE_SUFFIX} belongs"
            f" to no entry in {GENERAL_LAYER_PATH}; rename or remove it"
        )


def smell_pages(
    general: GeneralLayer,
    languages: Mapping[str, LanguageFile],
    prose: Mapping[SmellId, str],
) -> Mapping[SmellId, str]:
    """Return every smell's page, by ID, in the registry's order.

    A retired smell keeps its page, so a reader who meets its ID in an
    old report still finds what happened to it."""
    reject_a_prose_file_mismatch(prose, general.smells, SMELL_PROSE_DIRECTORY)
    headings = smell_headings(general)
    generated = generated_paragraphs(general, languages)
    return {
        smell_id: smell_page(
            headings[smell_id], generated.get(smell_id, ""), prose[smell_id]
        )
        for smell_id in general.smells
    }


def active_index_row(entry: ActiveSmell) -> TableRow:
    """Return one active smell's row in the index of every page."""
    fixes = ", ".join(
        short_transformation_link(named, SMELLS_TO_TRANSFORMATIONS)
        for named in entry.fix_ref
    )
    cells = (
        smell_link(entry.smell_id, SMELL_INDEX_TO_SMELLS),
        table_cell(entry.name),
        table_cell(neutral_sentence(entry.rule)),
        fixes or EMPTY_CELL,
    )
    return TableRow(entry.smell_id, severity_of(entry.smell_id), cells)


def retired_index_row(smell_id: SmellId) -> TableRow:
    """Return one retired smell's row in the index of every page.

    A retired smell states no rule and has no fix, so its row says only
    that it is retired.

    Example:
        >>> retired_index_row(SmellId("SMELL-C2")).cells
        ('[C2](SMELL-C2.md)', 'retired', '—', '—')
    """
    link = smell_link(smell_id, SMELL_INDEX_TO_SMELLS)
    cells = (link, RETIRED_HEADING_NAME, EMPTY_CELL, EMPTY_CELL)
    return TableRow(smell_id, severity_of(smell_id), cells)


def smell_index(general: GeneralLayer, fragment: str) -> str:
    """Return ``docs/smells/README.md``: a table of smells per
    severity."""
    active = active_smells_of(general)
    rows = [
        *(active_index_row(entry) for entry in active.values()),
        *(
            retired_index_row(smell_id)
            for smell_id in general.smells
            if smell_id not in active
        ),
    ]
    table = rule_table(rows, SMELL_INDEX_HEADER)
    body = spliced(fragment, table, SMELL_INDEX_FRAGMENT_PATH)
    return f"{GENERATED_NOTICE}\n\n{body}"


# --- One page per transformation -------------------------------------


def smells_fixed_by(
    general: GeneralLayer,
) -> Mapping[TransformationId, list[SmellId]]:
    """Return the active smells whose ``fix_ref`` names each
    transformation.

    Example:
        >>> from python_quality_analysis.registry_files import (
        ...     shipped_general_layer)
        >>> fixed = smells_fixed_by(shipped_general_layer())
        >>> fixed[TransformationId("T3")]
        ['SMELL-H2']
    """
    active = active_smells_of(general)
    return {
        transformation_id: [
            smell_id
            for smell_id, entry in active.items()
            if transformation_id in entry.fix_ref
        ]
        for transformation_id in general.transformations
    }


def see_smell_paragraph(smell_ids: Sequence[SmellId]) -> str:
    """Return the paragraph linking each smell a transformation fixes.

    Example:
        >>> see_smell_paragraph([SmellId("SMELL-H1")])
        '**See smell:** [SMELL-H1](../smells/SMELL-H1.md)'
        >>> print(see_smell_paragraph([]).replace("; ", ";\\n"))
        **See smell:** none;
        no active rule calls for this transformation.
    """
    if not smell_ids:
        return f"{SEE_SMELL_LABEL} {NO_SMELL_TEXT}"
    links = ", ".join(
        f"[{smell_id}]({TRANSFORMATIONS_TO_SMELLS}{smell_page_name(smell_id)})"
        for smell_id in smell_ids
    )
    return f"{SEE_SMELL_LABEL} {links}"


def transformation_page(
    transformation: Transformation, see_smell: str, prose: str
) -> str:
    """Return one transformation's page: heading, generated text, then
    prose.

    Example:
        >>> transformation = Transformation(
        ...     TransformationId("T3"), "Flatten", "Control flow nests")
        >>> page = transformation_page(transformation, "", "Body.\\n")
        >>> print(page.removeprefix(GENERATED_NOTICE))
        <BLANKLINE>
        <BLANKLINE>
        # T3: Flatten
        <BLANKLINE>
        **Trigger:** Control flow nests.
        <BLANKLINE>
        Body.
        <BLANKLINE>
    """
    parts = [
        GENERATED_NOTICE,
        f"# {transformation_heading(transformation)}",
        f"{TRIGGER_LABEL} {transformation.trigger}.",
        see_smell,
        prose.strip("\n"),
    ]
    return "\n\n".join(part for part in parts if part) + "\n"


def transformation_pages(
    general: GeneralLayer, prose: Mapping[TransformationId, str]
) -> Mapping[TransformationId, str]:
    """Return every transformation's page, by ID, in the registry's
    order."""
    reject_a_prose_file_mismatch(
        prose, general.transformations, TRANSFORMATION_PROSE_DIRECTORY
    )
    fixed = smells_fixed_by(general)
    return {
        transformation_id: transformation_page(
            transformation,
            see_smell_paragraph(fixed[transformation_id]),
            prose[transformation_id],
        )
        for transformation_id, transformation in (
            general.transformations.items()
        )
    }


def transformation_index_row(
    transformation: Transformation, smell_ids: Sequence[SmellId]
) -> str:
    """Return one transformation's row in the index of every page."""
    page = transformation_page_name(transformation.transformation_id)
    fixes = ", ".join(
        smell_link(smell_id, TRANSFORMATIONS_TO_SMELLS)
        for smell_id in smell_ids
    )
    cells = (
        f"[{transformation.transformation_id}]({page})",
        table_cell(transformation.name),
        table_cell(f"{transformation.trigger}."),
        fixes or EMPTY_CELL,
    )
    return f"| {' | '.join(cells)} |"


def transformation_index(general: GeneralLayer, fragment: str) -> str:
    """Return ``docs/transformations/README.md``: a row per
    transformation."""
    fixed = smells_fixed_by(general)
    header = TRANSFORMATION_INDEX_HEADER
    rows = [
        transformation_index_row(transformation, fixed[transformation_id])
        for transformation_id, transformation in (
            general.transformations.items()
        )
    ]
    table = "\n".join(
        [
            f"| {' | '.join(header)} |",
            f"|{'|'.join('----' for _ in header)}|",
            *rows,
        ]
    )
    body = spliced(fragment, table, TRANSFORMATION_INDEX_FRAGMENT_PATH)
    return f"{GENERATED_NOTICE}\n\n{body}"
