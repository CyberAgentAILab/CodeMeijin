"""SMELL-H10 violation: validation fallbacks written as conditional
expressions.

Both ternaries guard against a wrong type and fall back to a default
inline, hiding the validation from the reader (the pattern that
motivated this smell, from PR #349). See
`compliant_validation_fallback_ternary.py` for the guard-clause rewrite
(T16).
"""


def extract_edited_file_path(event: dict[str, object]) -> str:
    tool_input = event.get("tool_input", {})
    file_path = (
        tool_input.get("file_path", "") if isinstance(tool_input, dict) else ""
    )
    return file_path if isinstance(file_path, str) else ""
