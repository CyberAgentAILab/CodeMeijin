"""SMELL-H2 violation: an except handler is a branch and adds a level.

try body (transparent) -> except (1) -> if (2) -> for (3). The try body
always runs, so it adds nothing; the handler runs only when the read
failed, which is one more fact the reader must carry. See
`compliant_except_handler.py` for the extraction that flattens it (T3).
"""


def load_settings(path: str, fallback_paths: list[str]) -> str:
    try:
        with open(path, encoding="utf-8") as settings_file:
            return settings_file.read()
    except FileNotFoundError:
        if fallback_paths:
            for fallback_path in fallback_paths:
                print(f"settings not at {path}; try {fallback_path}")
        raise
