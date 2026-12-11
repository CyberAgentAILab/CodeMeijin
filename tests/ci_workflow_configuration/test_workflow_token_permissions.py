"""Expected verdicts for top-level permissions in workflow YAML."""

import pytest

from ci_workflow_configuration.workflow_token_permissions import (
    declares_top_level_permissions,
)

PERMISSION_DECLARATION_FORMS = [
    pytest.param("permissions:\n  contents: read\n", True, id="block-mapping"),
    pytest.param("permissions: read-all\n", True, id="read-all"),
    pytest.param("permissions: write-all\n", True, id="write-all"),
    pytest.param("permissions: {}\n", True, id="no-scopes"),
    pytest.param("'permissions': {}\n", True, id="quoted-key"),
    pytest.param(
        "permissions: # least privilege\n  contents: read\n",
        True,
        id="comment-before-mapping",
    ),
    pytest.param(
        "jobs:\n  build:\n    permissions:\n      contents: read\n",
        False,
        id="job-level-only",
    ),
    pytest.param("", False, id="absent"),
]


@pytest.mark.parametrize(
    "declaration, is_declared", PERMISSION_DECLARATION_FORMS
)
def test_the_scan_reads_every_way_of_writing_the_key(
    declaration: str, is_declared: bool
) -> None:
    workflow_text = f"name: Example\non: push\n{declaration}"
    assert declares_top_level_permissions(workflow_text) is is_declared


def test_the_table_rules_on_both_verdicts() -> None:
    """Fail when the rows stop covering one of the two answers.

    A table with only one verdict would pass against a scan that
    always returns that verdict.
    """
    verdicts = [form.values[1] for form in PERMISSION_DECLARATION_FORMS]
    assert any(verdicts)
    assert not all(verdicts)
