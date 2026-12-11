#!/usr/bin/env python3
"""Report workflows that lack a top-level permissions declaration.

A top-level declaration sets the scopes that jobs inherit. Requiring
the declaration keeps new jobs from inheriting repository defaults.

The command checks each workflow in a directory. An exemption names
an existing workflow that uses a separate credential and has no
permissions declaration.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import tyro
from tyro.conf import Positional

from ci_workflow_configuration.workflow_token_permissions import (
    declares_top_level_permissions,
)

# Report .yaml files because the repository uses .yml for workflows.
WORKFLOW_SUFFIX = "*.yml"
UNBOUND_WORKFLOW_SUFFIX = "*.yaml"

UNMATCHED_EXEMPTION = (
    "--exempt {name} does not match a discovered workflow. "
    "Remove the exemption or use an existing .yml workflow's filename."
)
NOW_DECLARED_EXEMPTION = (
    "{name} now declares a 'permissions:' block, so it no longer needs the "
    "exemption. Drop --exempt {name} and let the rule bind the file like "
    "every other workflow."
)


@dataclass(frozen=True)
class WorkflowPermissionCheckSettings:
    """Check that every workflow declares the token scopes it uses."""

    directory: Positional[str]
    """Directory holding the workflow files to check."""
    exempt: Annotated[tuple[str, ...], tyro.conf.UseAppendAction] = ()
    """Workflow with a separate token. Repeat the flag for each file."""


def workflow_files(directory: Path) -> list[Path]:
    """Return every workflow file in ``directory``, sorted."""
    return sorted(
        path for path in directory.glob(WORKFLOW_SUFFIX) if path.is_file()
    )


def workflows_bound_by_the_rule(
    workflows: list[Path], exempt: tuple[str, ...]
) -> list[Path]:
    """Return the workflows the rule binds, dropping the exempt names.

    Example:
        >>> from pathlib import Path
        >>> bound = workflows_bound_by_the_rule(
        ...     [Path("d/a.yml"), Path("d/b.yml")], ("b.yml",)
        ... )
        >>> [workflow.name for workflow in bound]
        ['a.yml']
    """
    return [workflow for workflow in workflows if workflow.name not in exempt]


def undeclared_permission_complaints(bound_workflows: list[Path]) -> list[str]:
    """Report workflows that lack a top-level declaration."""
    return [
        f"{workflow} declares no top-level 'permissions:' block, so its "
        f"GITHUB_TOKEN takes the repository default instead of the scopes "
        f"its steps use. Add the scopes it reads and writes between 'on:' "
        f"and 'jobs:' — 'contents: read' alone for a workflow that only "
        f"reads its checkout."
        for workflow in bound_workflows
        if not declares_top_level_permissions(
            workflow.read_text(encoding="utf-8")
        )
    ]


def stale_exemption_complaints(
    workflows: list[Path], exempt: tuple[str, ...]
) -> list[str]:
    """Report exemptions that have no matching undeclared workflow."""
    workflows_by_name = {workflow.name: workflow for workflow in workflows}
    unmatched = [name for name in exempt if name not in workflows_by_name]
    now_declared = [
        name
        for name in exempt
        if name in workflows_by_name
        and declares_top_level_permissions(
            workflows_by_name[name].read_text(encoding="utf-8")
        )
    ]
    return [UNMATCHED_EXEMPTION.format(name=name) for name in unmatched] + [
        NOW_DECLARED_EXEMPTION.format(name=name) for name in now_declared
    ]


def discovery_complaints(
    directory: Path,
    bound_workflows: list[Path],
    unbound_suffix_files: list[Path],
) -> list[str]:
    """Return why the discovery cannot be trusted, empty when it can.

    A run must check at least one workflow before it can pass.
    """
    if not directory.is_dir():
        return [f"{directory} is not a directory, so no workflow was checked."]
    if not bound_workflows:
        return [f"{directory} holds no {WORKFLOW_SUFFIX} the rule binds."]
    if unbound_suffix_files:
        return [
            f"{directory} holds {unbound_suffix_files}, which the "
            f"{WORKFLOW_SUFFIX} glob does not match, so the rule does not "
            f"bind them. Rename them to {WORKFLOW_SUFFIX}."
        ]
    return []


def _exit_with(complaint: str) -> None:
    """Print a complaint and exit with status 1."""
    print(complaint, file=sys.stderr)
    sys.exit(1)


def main() -> None:
    """Check the requested directory and exit 1 on a violation."""
    settings = tyro.cli(WorkflowPermissionCheckSettings)
    directory = Path(settings.directory)
    workflows = workflow_files(directory)
    bound_workflows = workflows_bound_by_the_rule(workflows, settings.exempt)
    complaints = (
        discovery_complaints(
            directory,
            bound_workflows,
            sorted(directory.glob(UNBOUND_WORKFLOW_SUFFIX)),
        )
        + stale_exemption_complaints(workflows, settings.exempt)
        + undeclared_permission_complaints(bound_workflows)
    )
    if complaints:
        _exit_with("\n".join(complaints))
    print(
        f"{len(bound_workflows)} workflows in {directory} declare permissions."
    )


if __name__ == "__main__":
    main()
