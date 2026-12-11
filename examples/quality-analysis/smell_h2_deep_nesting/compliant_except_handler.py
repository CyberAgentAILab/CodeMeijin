"""SMELL-H2 compliant counterpart: the handler body becomes a named
function.

Applies T3 (deep nesting flattening): reporting the fallbacks is a
distinct responsibility, so it moves out of the handler. What is left
inside the handler is one call, leaving the handler as the only level.
"""


def report_fallback_paths(
    missing_path: str, fallback_paths: list[str]
) -> None:
    for fallback_path in fallback_paths:
        print(f"settings not at {missing_path}; try {fallback_path}")


def load_settings(path: str, fallback_paths: list[str]) -> str:
    try:
        with open(path, encoding="utf-8") as settings_file:
            return settings_file.read()
    except FileNotFoundError:
        report_fallback_paths(path, fallback_paths)
        raise
