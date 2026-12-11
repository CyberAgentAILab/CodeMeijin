"""What ``python -m rule_documents --check`` reports for a stale
document."""

from __future__ import annotations

from pathlib import Path

import pytest
from fake_rule_ids import fake_smell_id, fake_transformation_id

import rule_documents.__main__ as rule_documents_command
from rule_documents.__main__ import (
    CHECKLIST_PATH,
    REGENERATE_COMMAND,
    GeneratedDocument,
    generated_documents,
    read_text,
    registry_inputs,
    report_stale_documents,
    write_documents,
)
from rule_documents.document_assembly import GENERATED_NOTICE


def test_documents_that_match_their_files_pass() -> None:
    current = [
        GeneratedDocument(document.path, read_text(document.path))
        for document in generated_documents(registry_inputs())
    ]
    assert report_stale_documents(current) == 0


def test_a_hand_edit_fails_naming_the_file_and_the_command(
    capsys: pytest.CaptureFixture[str],
) -> None:
    edited = GeneratedDocument(CHECKLIST_PATH, read_text(CHECKLIST_PATH) + "x")
    assert report_stale_documents([edited]) == 1
    message = capsys.readouterr().err
    assert CHECKLIST_PATH in message
    assert f"`{REGENERATE_COMMAND}`" in message
    assert REGENERATE_COMMAND == "uv run python -m rule_documents"


# A removed language leaves its rules document behind, a removed smell
# or transformation leaves its page behind, a removed skill leaves its
# SKILL.md behind, and the checker README stays behind once rules/ no
# longer generates it.
ORPHAN_PATHS = [
    ".claude/rules/go.md",
    f"docs/smells/{fake_smell_id('M9')}.md",
    f"docs/transformations/{fake_transformation_id('99')}.md",
    "skills/removed-skill/SKILL.md",
    ".claude/skills/removed-skill/SKILL.md",
    ".agents/skills/removed-skill/SKILL.md",
    "src/python_quality_analysis/README.md",
]
HAND_WRITTEN_PATH = ".claude/rules/notes.md"
KEPT = GeneratedDocument(CHECKLIST_PATH, f"{GENERATED_NOTICE}\n")


@pytest.fixture(params=ORPHAN_PATHS)
def orphan_path(request: pytest.FixtureRequest) -> str:
    """One generated document that rules/ no longer generates."""
    path: str = request.param
    return path


@pytest.fixture
def root_with_an_orphan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, orphan_path: str
) -> Path:
    """A root holding the checklist, an orphan, and a hand-written
    file."""
    for path, text in (
        (CHECKLIST_PATH, KEPT.text),
        (orphan_path, f"{GENERATED_NOTICE}\n"),
        (HAND_WRITTEN_PATH, "Hand-written.\n"),
    ):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    monkeypatch.setattr(rule_documents_command, "REPOSITORY_ROOT", tmp_path)
    return tmp_path


def test_a_document_rules_no_longer_generates_fails_the_check(
    root_with_an_orphan: Path,
    orphan_path: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert report_stale_documents([KEPT]) == 1
    message = capsys.readouterr().err
    assert orphan_path in message
    assert HAND_WRITTEN_PATH not in message


def test_regeneration_removes_only_the_orphan(
    root_with_an_orphan: Path, orphan_path: str
) -> None:
    write_documents([KEPT])
    assert not (root_with_an_orphan / orphan_path).exists()
    assert (root_with_an_orphan / HAND_WRITTEN_PATH).exists()
    assert report_stale_documents([KEPT]) == 0


def test_writing_creates_a_page_directory_that_does_not_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rule_documents_command, "REPOSITORY_ROOT", tmp_path)
    page = GeneratedDocument("docs/transformations/T1.md", "Page.\n")
    write_documents([page])
    assert (tmp_path / page.path).read_text(encoding="utf-8") == page.text


# Codex reads repository skills from .agents/skills/ and Claude Code
# from .claude/skills/. Both agents must be handed the same text, with
# the frontmatter first, where each agent reads a skill's name.
AGENT_SKILL_DIRECTORIES = (".agents/skills", ".claude/skills")
DEVELOPMENT_SKILLS = ["derive-prose-facts"]


@pytest.mark.parametrize("skill_name", DEVELOPMENT_SKILLS)
def test_each_agent_is_handed_the_same_development_skill(
    skill_name: str,
) -> None:
    by_path = {
        document.path: document.text
        for document in generated_documents(registry_inputs())
    }
    copies = [
        by_path[f"{directory}/{skill_name}/SKILL.md"]
        for directory in AGENT_SKILL_DIRECTORIES
    ]
    assert copies[0] == copies[1]
    assert copies[0].startswith(f"---\nname: {skill_name}\n")
    assert GENERATED_NOTICE in copies[0]
