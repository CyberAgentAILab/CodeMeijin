"""Where each transformation's page is, and what its heading says.

A JSON record and a generated document both point a reader at the page
of one transformation, so both derive the path here from the registry's
ID. Neither writes a path by hand. The file name is the ID alone, so a
renamed transformation keeps its path.
"""

from __future__ import annotations

from python_quality_analysis.rule_registry import (
    ActiveSmell,
    GeneralLayer,
    SmellId,
    Transformation,
    TransformationId,
)

TRANSFORMATION_DIRECTORY = "docs/transformations"


def transformation_page_name(transformation_id: TransformationId) -> str:
    """Return the file name of one transformation's page.

    Example:
        >>> transformation_page_name(TransformationId("T3"))
        'T3.md'
    """
    return f"{transformation_id}.md"


def transformation_heading(transformation: Transformation) -> str:
    """Return the heading the page gives one transformation.

    Example:
        >>> transformation = Transformation(
        ...     TransformationId("T3"), "Deep Nesting", "")
        >>> transformation_heading(transformation)
        'T3: Deep Nesting'
    """
    return f"{transformation.transformation_id}: {transformation.name}"


def fix_references_of(general: GeneralLayer) -> dict[SmellId, str]:
    """Return the page of each active smell's first fix.

    The first transformation a smell's ``fix_ref`` names is the one its
    fix sentence leads with. A smell whose ``fix_ref`` is empty has no
    entry.

    Example:
        >>> from python_quality_analysis.registry_files import (
        ...     shipped_general_layer)
        >>> references = fix_references_of(shipped_general_layer())
        >>> references[SmellId("SMELL-H2")]
        'docs/transformations/T3.md'
    """
    return {
        smell_id: TRANSFORMATION_DIRECTORY
        + "/"
        + transformation_page_name(smell.fix_ref[0])
        for smell_id, smell in general.smells.items()
        if isinstance(smell, ActiveSmell) and smell.fix_ref
    }
