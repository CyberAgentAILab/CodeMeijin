"""SMELL-H10 compliant counterpart: each validation becomes a guard
clause.

Applies T16 (guard expression to early returns): every invalid shape
exits at the top with the default, and the happy path reads straight
down.
"""


def extract_edited_file_path(event: dict[str, object]) -> str:
    tool_input = event.get("tool_input", {})
    if not isinstance(tool_input, dict):
        return ""
    file_path = tool_input.get("file_path", "")
    if not isinstance(file_path, str):
        return ""
    return file_path
