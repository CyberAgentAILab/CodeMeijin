"""Check a PR title against Conventional Commits rules."""

import sys

from validate_commit_messages import (
    build_conventional_pattern,
    load_allowed_types,
)

CONFIG_PATH = "release-please-config.json"


def _validate_title(title: str) -> int:
    try:
        allowed_types = load_allowed_types(CONFIG_PATH)
    except (OSError, ValueError) as error:
        print(f"Cannot read {CONFIG_PATH}: {error}", file=sys.stderr)
        return 2
    pattern = build_conventional_pattern(allowed_types)
    if pattern.fullmatch(title):
        print("The PR title follows Conventional Commits.")
        return 0
    print(
        "Invalid PR title. Expected <type>[(<scope>)][!]: <description>\n"
        "Example: fix(parser): handle empty input\n"
        f"Allowed types: {', '.join(allowed_types)}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(_validate_title(sys.argv[1]))
