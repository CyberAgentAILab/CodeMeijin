#!/usr/bin/env python3
"""Validate YAML file syntax."""

import sys

import yaml


def require_one_file_path(argv: list[str]) -> str:
    """Return the one file path the script was called with.

    A malformed call exits 1 rather than returning, because
    validate-syntax.sh reads only the exit code: a wrong invocation has
    to fail as loudly as a genuinely broken file, or CI reports a file
    as valid that was never read.
    """
    if len(argv) != 2:
        print("Usage: validate_yaml.py <file>", file=sys.stderr)
        sys.exit(1)
    return argv[1]


def find_yaml_error_message(file_path: str) -> str | None:
    """Return what stopped file_path from parsing, or None if it parsed.

    Reading failures are reported in the same form as syntax failures:
    this is a CI syntax gate, and a traceback would bury the one line a
    reader needs.
    """
    try:
        with open(file_path, "r") as yaml_file:
            yaml.safe_load(yaml_file)
    except yaml.YAMLError as error:
        return f"YAML syntax error: {error}"
    except Exception as error:
        return f"Error: {error}"
    return None


def main() -> None:
    file_path = require_one_file_path(sys.argv)
    error_message = find_yaml_error_message(file_path)
    if error_message is not None:
        print(error_message, file=sys.stderr)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
