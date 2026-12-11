"""Check the plugin package consumed outside the repository."""

import json
import re
import subprocess
from collections import Counter
from pathlib import Path

import pytest

from rule_documents.__main__ import CHECKLIST_PATH, SMELL_DIRECTORY

ROOT = Path(__file__).resolve().parents[2]
CODEX_MANIFEST = ".codex-plugin/plugin.json"
CLAUDE_MANIFEST = ".claude-plugin/plugin.json"
MANIFESTS = (CODEX_MANIFEST, CLAUDE_MANIFEST)
MARKETPLACE = ".claude-plugin/marketplace.json"
INSTALL_DOCUMENTS = ("README.md", "docs/index.md")
# Each command line states one install target, so each is compared on
# its own: a correct line elsewhere cannot hide a stale one.
INSTALL_COMMAND = re.compile(
    r"^\s*(?:/plugin install|codex plugin add) (\S+)", re.MULTILINE
)
PROMISED_NAMES = re.compile(
    r"the plugin name `([^`]+)` and the marketplace name `([^`]+)`"
)
PLUGIN_ROOT_PATH = re.compile(r"\$\{(?:CLAUDE_)?PLUGIN_ROOT\}/([^\s\"]+)")
HOOK_LIST_START = "<!-- codex-hook-trust-list:start -->"
HOOK_LIST_END = "<!-- codex-hook-trust-list:end -->"
HOOK_LIST_ENTRY = re.compile(r"- `([^`]+)` \(`([^`]+)`\)(?: — .+)?")
SKILL_NAME = re.compile(r"^name: (\S+)$", re.MULTILINE)
SKILL_PHRASE = re.compile(r"`/?([a-z][a-z-]*)` skill")


def test_manifest_versions_match_release() -> None:
    """Both agent manifests track the released guideline version."""
    version = json.loads((ROOT / ".release-please-manifest.json").read_text())[
        "."
    ]
    for manifest in MANIFESTS:
        assert json.loads((ROOT / manifest).read_text())["version"] == version


def test_session_checklist_fits_context() -> None:
    """The session text fits the limit.

    CI checks that it tracks rules/.
    """
    assert len((ROOT / "hooks/checklist.txt").read_text()) < 9000


def test_session_hook_finds_packaged_checklist(tmp_path: Path) -> None:
    """A session outside the checkout receives the checklist."""
    import os

    result = subprocess.run(
        ["sh", str(ROOT / "hooks/session-start.sh")],
        cwd=tmp_path,
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)},
        capture_output=True,
        text=True,
        check=True,
    )
    assert "SMELL-C1" in result.stdout
    assert str(ROOT) in result.stdout


def test_manifests_agree_on_shared_fields() -> None:
    """Each agent shows the same plugin, whichever manifest it reads."""
    manifests = [json.loads((ROOT / name).read_text()) for name in MANIFESTS]
    shared_fields = set.intersection(
        *(set(manifest) for manifest in manifests)
    )
    for field in shared_fields:
        values = {json.dumps(manifest[field]) for manifest in manifests}
        assert len(values) == 1, field


def packaged_names() -> tuple[str, str]:
    plugin_name = json.loads((ROOT / CLAUDE_MANIFEST).read_text())["name"]
    marketplace = json.loads((ROOT / MARKETPLACE).read_text())
    assert [entry["name"] for entry in marketplace["plugins"]] == [plugin_name]
    return plugin_name, marketplace["name"]


def test_every_install_command_names_the_packaged_plugin() -> None:
    """The install commands name the plugin the manifests declare."""
    plugin_name, marketplace_name = packaged_names()
    for document in INSTALL_DOCUMENTS:
        targets = INSTALL_COMMAND.findall((ROOT / document).read_text())
        assert targets, document
        assert set(targets) == {f"{plugin_name}@{marketplace_name}"}, document


def _hook_script_name(command: str) -> str:
    paths = PLUGIN_ROOT_PATH.findall(command)
    assert len(paths) == 1, command
    return Path(paths[0]).name


def _packaged_codex_hooks() -> Counter[tuple[str, str]]:
    manifest = json.loads((ROOT / CODEX_MANIFEST).read_text())
    hooks = json.loads((ROOT / manifest["hooks"]).read_text())["hooks"]
    return Counter(
        (event, _hook_script_name(hook["command"]))
        for event, groups in hooks.items()
        for group in groups
        for hook in group["hooks"]
    )


def _documented_codex_hooks(document: str) -> Counter[tuple[str, str]]:
    text = (ROOT / document).read_text()
    assert text.count(HOOK_LIST_START) == 1, document
    assert text.count(HOOK_LIST_END) == 1, document
    _, _, after_start = text.partition(HOOK_LIST_START)
    hook_list, end_marker, _ = after_start.partition(HOOK_LIST_END)
    assert end_marker, document
    entries = [line.strip() for line in hook_list.splitlines() if line.strip()]
    matches = [HOOK_LIST_ENTRY.fullmatch(entry) for entry in entries]
    assert entries and all(matches), document
    return Counter((match[1], match[2]) for match in matches if match)


@pytest.mark.parametrize("document", INSTALL_DOCUMENTS)
def test_documented_codex_hooks_match_the_plugin(document: str) -> None:
    assert _documented_codex_hooks(document) == _packaged_codex_hooks()


def test_the_compatibility_promise_names_the_packaged_plugin() -> None:
    promise = PROMISED_NAMES.search((ROOT / "docs/index.md").read_text())
    assert promise is not None
    assert promise.groups() == packaged_names()


def skill_name(skill_text: str) -> str:
    match = SKILL_NAME.search(skill_text)
    assert match is not None, "SKILL.md has no name line"
    return match.group(1)


def packaged_skill_names() -> list[str]:
    return [
        skill_name(path.read_text())
        for path in sorted((ROOT / "skills").glob("*/SKILL.md"))
    ]


def test_the_setup_guide_names_only_packaged_skills() -> None:
    """A renamed skill fails here, not in a reader's agent session.

    Each phrase that names a skill is compared on its own, so a correct
    phrase elsewhere cannot hide a stale one.
    """
    guide = (ROOT / "docs/index.md").read_text()
    named = SKILL_PHRASE.findall(guide)
    packaged = packaged_skill_names()
    assert set(named) <= set(packaged)
    assert set(packaged) <= set(named)


def test_the_checker_readme_names_the_quality_fix_skill() -> None:
    readme = (ROOT / "src/python_quality_analysis/README.md").read_text()
    assert "quality-fix" in packaged_skill_names()
    assert "`/quality-fix`" in readme


def test_every_hook_command_names_a_packaged_file() -> None:
    """A moved hook script fails here, not in a consumer's session."""
    codex_manifest = json.loads((ROOT / CODEX_MANIFEST).read_text())
    for config_path in ("hooks/hooks.json", codex_manifest["hooks"]):
        _assert_hook_commands_exist(ROOT / config_path)


def _assert_hook_commands_exist(config_path: Path) -> None:
    commands = [
        hook["command"]
        for groups in json.loads(config_path.read_text())["hooks"].values()
        for group in groups
        for hook in group["hooks"]
    ]
    paths = [
        path
        for command in commands
        for path in PLUGIN_ROOT_PATH.findall(command)
    ]
    assert len(paths) == len(commands)
    assert [path for path in paths if not (ROOT / path).is_file()] == []


def test_codex_installs_compatible_manifest_with_both_hooks() -> None:
    """Codex CLI 0.173.0 bypasses local hooks with a root manifest."""
    assert not (ROOT / "plugin.json").exists()
    manifest = json.loads((ROOT / CODEX_MANIFEST).read_text())
    hooks = json.loads((ROOT / manifest["hooks"]).read_text())["hooks"]
    assert set(hooks) == {"SessionStart", "PostToolUse"}


def test_quality_hook_launches_its_module_in_isolated_python() -> None:
    """The hook ignores the inherited Python import path."""
    script = (ROOT / "hooks/check-quality.sh").read_text()
    assert "python -I -m python_quality_analysis.claude_code_hook" in script


def test_session_text_names_paths_the_plugin_holds() -> None:
    """The paths the session text names exist in the package."""
    session_text = (ROOT / "hooks/checklist.txt").read_text()
    for path in (CHECKLIST_PATH, SMELL_DIRECTORY):
        assert path in session_text
        assert (ROOT / path).exists()
