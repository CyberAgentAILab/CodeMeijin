"""Guards the console-script registration in pyproject.toml.

Every CLI module ships a ``main`` entry point; a regression here
previously let the package docstring advertise console scripts that
pyproject never registered. These tests assert the declared scripts and
their targets stay in sync, reading pyproject.toml directly so they do
not depend on a reinstall.
"""

import importlib
import tomllib
from pathlib import Path
from typing import cast

PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"

EXPECTED_SCRIPTS = {
    "analyze-call-graph": "python_quality_analysis.analyze_call_graph:main",
    "check-principles-links": (
        "documentation_architecture.check_principles_links:main"
    ),
    "check-quality": "python_quality_analysis.check_quality:main",
    "check-workflow-permissions": (
        "ci_workflow_configuration.check_workflow_permissions:main"
    ),
    "count-statements": "python_quality_analysis.statement_counting:main",
    "quality-check-hook": "python_quality_analysis.claude_code_hook:main",
}


def _declared_scripts() -> dict[str, str]:
    parsed = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    return cast(dict[str, str], parsed["project"]["scripts"])


def test_declared_scripts_match_expected() -> None:
    assert _declared_scripts() == EXPECTED_SCRIPTS


def test_every_declared_script_target_resolves_to_a_callable() -> None:
    # test_declared_scripts_match_expected already pins each target
    # string (including the `:main` suffix); this guards against a dead
    # entry point whose module or function no longer exists.
    for target in _declared_scripts().values():
        module_name, function_name = target.rsplit(":", 1)
        module = importlib.import_module(module_name)
        assert callable(getattr(module, function_name))
