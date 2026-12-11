"""Check whether workflow YAML declares top-level token permissions."""

import yaml

TOP_LEVEL_PERMISSIONS_KEY = "permissions"


def declares_top_level_permissions(workflow_text: str) -> bool:
    """Find a permissions key in the top-level YAML mapping.

    Example:
        >>> declares_top_level_permissions("'permissions': {}\\n")
        True
        >>> job_only = "jobs:\\n  build:\\n    permissions: {}"
        >>> declares_top_level_permissions(job_only)
        False
    """
    parsed = yaml.safe_load(workflow_text)
    if not isinstance(parsed, dict):
        raise ValueError("Workflow YAML must contain a top-level mapping.")
    return TOP_LEVEL_PERMISSIONS_KEY in parsed
