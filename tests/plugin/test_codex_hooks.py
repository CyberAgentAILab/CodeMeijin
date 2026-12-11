"""Exercise the Codex hooks with events and real checker output."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIOLATION = (
    "def total(first, second, third, fourth, fifth, sixth):\n    return 0\n"
)


def _patch_feedback(
    directory: Path, patch: str
) -> subprocess.CompletedProcess[str]:
    event = {
        "hook_event_name": "PostToolUse",
        "cwd": str(directory),
        "tool_name": "apply_patch",
        "tool_input": {"command": patch},
    }
    return subprocess.run(
        [sys.executable, "-m", "python_quality_analysis.codex_hook"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=True,
    )


def test_startup_injects_checklist_without_uv(tmp_path: Path) -> None:
    result = subprocess.run(
        ["/bin/sh", str(ROOT / "hooks/codex-session-start.sh")],
        cwd=tmp_path,
        env={**os.environ, "PATH": "/bin", "PLUGIN_ROOT": str(ROOT)},
        capture_output=True,
        text=True,
        check=True,
    )
    assert "SMELL-C1" in result.stdout
    assert "uv is unavailable" in result.stdout


def test_patch_reports_new_and_moved_python_files(tmp_path: Path) -> None:
    for name in ("new file.py", "renamed.py", "deleted.py", "notes.md"):
        (tmp_path / name).write_text(VIOLATION, encoding="utf-8")
    result = _patch_feedback(
        tmp_path,
        """*** Begin Patch
*** Add File: new file.py
+new source
*** Update File: original.py
*** Move to: renamed.py
@@
-old source
+updated source
*** Delete File: deleted.py
*** Update File: notes.md
@@
-old source
+updated source
*** End Patch
""",
    )
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["hookEventName"] == "PostToolUse"
    report = output["additionalContext"]
    assert report.count("[SMELL-H1]") == 2
    assert "new file.py" in report
    assert "renamed.py" in report


def test_clean_patch_produces_no_feedback(tmp_path: Path) -> None:
    (tmp_path / "clean.py").write_text("value = 0\n", encoding="utf-8")
    result = _patch_feedback(
        tmp_path,
        "*** Begin Patch\n*** Add File: clean.py\n+value = 0\n*** End Patch",
    )
    assert result.stdout == ""


def test_patch_reports_a_shared_finding_once(tmp_path: Path) -> None:
    (tmp_path / "shared.py").write_text(VIOLATION, encoding="utf-8")
    (tmp_path / "caller.py").write_text(
        "from shared import total\n\n"
        "def entry():\n"
        "    return total(1, 2, 3, 4, 5, 6)\n",
        encoding="utf-8",
    )
    result = _patch_feedback(
        tmp_path,
        """*** Begin Patch
*** Update File: caller.py
*** Update File: shared.py
*** End Patch
""",
    )
    output = json.loads(result.stdout)["hookSpecificOutput"]
    report = output["additionalContext"]
    assert report.count("[SMELL-H1]") == 1
    assert "shared.py:1" in report


def test_patch_reports_findings_after_a_syntax_error(tmp_path: Path) -> None:
    (tmp_path / "broken.py").write_text("def broken(\n", encoding="utf-8")
    (tmp_path / "valid.py").write_text(VIOLATION, encoding="utf-8")
    result = _patch_feedback(
        tmp_path,
        """*** Begin Patch
*** Update File: broken.py
*** Update File: valid.py
*** End Patch
""",
    )
    output = json.loads(result.stdout)["hookSpecificOutput"]
    report = output["additionalContext"]
    assert "broken.py: SyntaxError" in report
    assert "[SMELL-H1] HIGH error  valid.py:1" in report


def test_edit_hook_rejects_a_patch_without_an_envelope(tmp_path: Path) -> None:
    (tmp_path / "existing.py").write_text(VIOLATION)
    event = {
        "hook_event_name": "PostToolUse",
        "cwd": str(tmp_path),
        "tool_name": "apply_patch",
        "tool_input": {"command": "*** Add File: existing.py"},
    }
    result = subprocess.run(
        [sys.executable, "-m", "python_quality_analysis.codex_hook"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert result.stdout == ""
    assert "apply_patch" in result.stderr
