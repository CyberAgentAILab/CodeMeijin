"""Report Python quality findings after Codex applies a patch."""

import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

from python_quality_analysis.hook_quality_report import quality_report

PATCH_TARGET = re.compile(
    r"^\*\*\* (?:Add|Update) File: ([^\r\n]+)"
    r"(?:\r?\n\*\*\* Move to: ([^\r\n]+))?",
    re.MULTILINE,
)


class _PatchEvent(NamedTuple):
    directory: Path
    paths: tuple[Path, ...]


def _parse_patch_event(event: object) -> _PatchEvent:
    match event:
        case {
            "hook_event_name": "PostToolUse",
            "tool_name": "apply_patch",
            "cwd": str(directory),
            "tool_input": {"command": str(patch)},
        }:
            pass
        case _:
            raise ValueError("Expected an apply_patch PostToolUse event")
    working_directory = Path(directory)
    if not working_directory.is_absolute() or "\0" in directory:
        raise ValueError("Expected an absolute working directory")
    return _PatchEvent(
        working_directory, _parse_patch_paths(working_directory, patch)
    )


def _parse_patch_paths(directory: Path, patch: str) -> tuple[Path, ...]:
    lines = patch.strip().splitlines()
    if lines[:1] != ["*** Begin Patch"] or lines[-1:] != ["*** End Patch"]:
        raise ValueError("Invalid apply_patch input: missing patch envelope")
    if "\0" in patch:
        raise ValueError("Invalid apply_patch input: contains a null byte")
    return tuple(
        dict.fromkeys(
            directory / (destination or original)
            for original, destination in PATCH_TARGET.findall(patch)
        )
    )


def _feedback_json(report: str) -> str:
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": (
                    "Apply the coding guideline to these Python findings. "
                    "Read the linked fix before changing code.\n\n" + report
                ),
            }
        }
    )


def _main() -> None:
    """Read a Codex edit event and send checker feedback on stdout."""
    try:
        event = _parse_patch_event(json.loads(sys.stdin.read()))
    except ValueError as error:
        raise SystemExit(f"Invalid Codex hook event: {error}") from error
    files = [
        str(path)
        for path in event.paths
        if path.suffix == ".py" and path.is_file()
    ]
    report = quality_report(files, str(event.directory), [])
    if report:
        print(_feedback_json(report))


if __name__ == "__main__":
    _main()
