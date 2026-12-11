#!/usr/bin/env python3
"""Claude Code PostToolUse hook: quality-check the edited Python file.

Reads the PostToolUse event JSON from stdin. When the edited file is a
Python file with violations, prints the check_quality report to stderr
and exits 2 — Claude Code feeds that output back to the model so it can
fix the violations while the file is still fresh in its context. A
violation of a ``warn`` rule is fed back too, so new code follows the
rule before the rule fails CI.

Its own arguments are handed to check_quality unchanged, so registering
the hook with ``--exclude 'examples/**'`` skips the same paths a manual
run and the CI job skip. The exclusion rule lives in the checker; the
hook only carries the patterns across.

Register in .claude/settings.json; see "Automatic checks in Claude Code"
in src/python_quality_analysis/README.md for the settings snippet.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from python_quality_analysis.hook_quality_report import quality_report

# Claude Code convention: exit 2 from a PostToolUse hook feeds stderr
# back to the model as feedback on the tool call it just made.
VIOLATION_FEEDBACK_EXIT_CODE = 2


def _file_path_in_event(event: object) -> str:
    """The edited path a decoded event holds, or "" if its shape is not
    that.

    Every level is checked rather than assumed, because the event
    arrives from outside the process: a non-object event, a non-object
    tool_input and a non-string file_path all mean the same thing here —
    no Python file to check — so all three return the empty path rather
    than raising.

    Example:
        >>> _file_path_in_event({"tool_input": {"file_path": "m.py"}})
        'm.py'
        >>> _file_path_in_event({"tool_input": {"file_path": 7}})
        ''
        >>> _file_path_in_event([])
        ''
    """
    if not isinstance(event, dict):
        return ""
    tool_input = event.get("tool_input", {})
    if not isinstance(tool_input, dict):
        return ""
    file_path = tool_input.get("file_path", "")
    if not isinstance(file_path, str):
        return ""
    return file_path


def edited_file_path(event_text: str) -> str:
    """Extract the edited file path from PostToolUse event JSON.

    Example:
        >>> edited_file_path('{"tool_input": {"file_path": "m.py"}}')
        'm.py'
        >>> edited_file_path("not json")
        ''
        >>> edited_file_path("123")  # valid JSON, but not an object
        ''
    """
    try:
        event = json.loads(event_text)
    except json.JSONDecodeError:
        return ""
    return _file_path_in_event(event)


def is_checkable_python_file(file_path: str) -> bool:
    """Return True when the path is an existing Python source file.

    Example:
        >>> is_checkable_python_file("missing_directory/missing.py")
        False
        >>> is_checkable_python_file("README.md")
        False
    """
    return file_path.endswith(".py") and Path(file_path).is_file()


def absolute_edited_path(file_path: str, project_root: str) -> str:
    """Resolve an event's file path against the project root.

    Claude Code passes the project root via ``CLAUDE_PROJECT_DIR``; a
    relative event path must be resolved against it rather than the
    hook's cwd. An already-absolute path is returned unchanged
    (``os.path.join`` semantics).

    Example:
        >>> absolute_edited_path("pkg/m.py", "/proj")
        '/proj/pkg/m.py'
        >>> absolute_edited_path("/abs/m.py", "/proj")
        '/abs/m.py'
    """
    return os.path.join(project_root, file_path)


def main() -> None:
    """Entry point: check the edited file, feed violations back to
    Claude."""
    file_path = edited_file_path(sys.stdin.read())
    project_root = os.environ.get("CLAUDE_PROJECT_DIR", ".")
    absolute_path = absolute_edited_path(file_path, project_root)
    if not is_checkable_python_file(absolute_path):
        return
    report = quality_report([absolute_path], project_root, sys.argv[1:])
    if not report:
        return
    print(report, file=sys.stderr)
    sys.exit(VIOLATION_FEEDBACK_EXIT_CODE)


if __name__ == "__main__":
    main()
