#!/usr/bin/env python3
"""Validate commit messages against the repo's allowed commit types.

The single source of truth for allowed commit types is the
``changelog-sections`` list in ``release-please-config.json``. This
script reads those types and checks that every commit subject in a
range (or a single ``--message``) follows Conventional Commits form
using exactly those types.

Auto-generated subjects fall into two categories. Workflow noise
(``Merge ``, ``fixup!``, ``squash!``, ``amend!``) is always accepted:
in squash-merge and autosquash flows these subjects are erased before
they reach the default branch, and rejecting them would break branch
updates via ``git merge`` during review even in repositories that do
merge them. Release-semantic subjects (``Revert "``,
``Reapply "``) are rejected unless ``--allow-revert-commits`` is given:
Release Please ignores them, so a squash-merged raw revert would skip
the changelog and version bump.

Exit codes: 0 when every subject is allowed, 1 when a commit message is
invalid, and 2 when the validator itself cannot run (missing/malformed
config or a failing ``git`` invocation).
"""

import argparse
import json
import re
import subprocess
import sys


def extract_allowed_types(config: dict[str, object]) -> tuple[str, ...]:
    """Return commit types from a parsed release-please config.

    Args:
        config: The parsed contents of a release-please config file.

    Returns:
        The commit types under the ``.`` package's
        ``changelog-sections``, in file order.

    Raises:
        ValueError: If the config is missing the ``packages['.']``
            entry, lists no changelog sections, or has a section
            whose ``type`` is missing, empty, or not a string.

    Example:
        >>> extract_allowed_types({"packages": {".": {
        ...     "changelog-sections": [
        ...         {"type": "feat"}, {"type": "fix"}]}}})
        ('feat', 'fix')
        >>> extract_allowed_types({"packages": {}})
        Traceback (most recent call last):
        ValueError: config has no packages['.'] entry
        >>> extract_allowed_types({"packages": {".": {
        ...     "changelog-sections": [{"section": "Features"}]}}})
        Traceback (most recent call last):
        ValueError: a changelog-section is missing its 'type'
    """
    packages = config.get("packages")
    if not isinstance(packages, dict) or "." not in packages:
        raise ValueError("config has no packages['.'] entry")
    sections = packages["."].get("changelog-sections")
    if not sections:
        raise ValueError("release-please config lists no commit types")
    return tuple(extract_section_type(section) for section in sections)


def extract_section_type(section: object) -> str:
    """Return one changelog section's commit type.

    A missing, empty, or non-string ``type`` must fail here with a
    clear configuration error: letting it through would either crash
    ``re.escape`` with a traceback (exit 1 instead of the documented
    validator-error exit 2) or, for an empty string, compile a pattern
    with an empty alternative that accepts subjects with no type.

    Example:
        >>> extract_section_type({"type": "feat"})
        'feat'
        >>> extract_section_type({"section": "Features"})
        Traceback (most recent call last):
        ValueError: a changelog-section is missing its 'type'
        >>> extract_section_type(  # doctest: +NORMALIZE_WHITESPACE
        ...     {"type": ""})
        Traceback (most recent call last):
        ValueError: a changelog-section 'type' must be a non-empty
        string
        >>> extract_section_type(  # doctest: +NORMALIZE_WHITESPACE
        ...     {"type": 3})
        Traceback (most recent call last):
        ValueError: a changelog-section 'type' must be a non-empty
        string
    """
    if not isinstance(section, dict) or "type" not in section:
        raise ValueError("a changelog-section is missing its 'type'")
    commit_type = section["type"]
    if not isinstance(commit_type, str) or not commit_type:
        raise ValueError(
            "a changelog-section 'type' must be a non-empty string"
        )
    return commit_type


def load_allowed_types(config_path: str) -> tuple[str, ...]:
    """Read and return allowed commit types from a config file."""
    with open(config_path, encoding="utf-8") as config_file:
        return extract_allowed_types(json.load(config_file))


def build_conventional_pattern(
    allowed_types: tuple[str, ...],
) -> re.Pattern[str]:
    """Return a compiled Conventional Commits pattern for the types.

    Args:
        allowed_types: The commit types to accept.

    Returns:
        A pattern matching ``<type>(<scope>)!: <description>`` where
        the scope and ``!`` are optional. The description must start
        with a non-whitespace character, so whitespace-only
        descriptions are rejected.

    Example:
        >>> pattern = build_conventional_pattern(("feat", "fix"))
        >>> bool(pattern.match("feat(api)!: add thing"))
        True
        >>> bool(pattern.match("chore: not allowed"))
        False
        >>> bool(pattern.match("feat:  "))
        False
    """
    escaped_types = [re.escape(commit_type) for commit_type in allowed_types]
    joined_types = "|".join(escaped_types)
    return re.compile(rf"^({joined_types})(\([^()]+\))?!?: \S.*")


# Auto-generated subjects that squash merge or autosquash typically
# erase before they reach the default branch; rejecting them would only
# break branch updates (git merge / GitHub "Update branch") during
# review, even in repositories whose merges do land on the default
# branch.
WORKFLOW_NOISE_PREFIXES = ("Merge ", "fixup! ", "squash! ", "amend! ")

# Auto-generated subjects that survive a squash merge with release
# consequences: Release Please ignores them, so the revert (or reapply)
# would skip the changelog and never bump a version.
RELEASE_SEMANTIC_PREFIXES = ('Revert "', 'Reapply "')


def is_workflow_noise_commit(subject: str) -> bool:
    """Return True for auto-generated subjects erased before release.

    Example:
        >>> is_workflow_noise_commit("Merge branch 'main'")
        True
        >>> is_workflow_noise_commit("fixup! feat: add thing")
        True
        >>> is_workflow_noise_commit("squash! feat: add thing")
        True
        >>> is_workflow_noise_commit("amend! feat: add thing")
        True
        >>> is_workflow_noise_commit('Revert "feat: add thing"')
        False
        >>> is_workflow_noise_commit("feat: add thing")
        False
    """
    return subject.startswith(WORKFLOW_NOISE_PREFIXES)


def is_release_semantic_commit(subject: str) -> bool:
    """Return True for auto-generated Revert/Reapply subjects.

    Example:
        >>> is_release_semantic_commit('Revert "feat: add thing"')
        True
        >>> is_release_semantic_commit('Reapply "feat: add thing"')
        True
        >>> is_release_semantic_commit("Merge branch 'main'")
        False
        >>> is_release_semantic_commit("feat: add thing")
        False
    """
    return subject.startswith(RELEASE_SEMANTIC_PREFIXES)


def is_valid_subject(
    subject: str, pattern: re.Pattern[str], allow_revert: bool
) -> bool:
    """Return True if the subject is an allowed commit message.

    Args:
        subject: The commit subject line to check.
        pattern: The compiled Conventional Commits pattern.
        allow_revert: Whether to accept Revert/Reapply subjects.

    Returns:
        True when the subject is acceptable, otherwise False.

    Example:
        >>> pattern = build_conventional_pattern(("feat",))
        >>> is_valid_subject("feat: x", pattern, False)
        True
        >>> is_valid_subject("Merge branch 'main'", pattern, False)
        True
        >>> is_valid_subject("fixup! feat: x", pattern, False)
        True
        >>> is_valid_subject('Revert "feat: x"', pattern, False)
        False
        >>> is_valid_subject('Revert "feat: x"', pattern, True)
        True
        >>> is_valid_subject('Reapply "feat: x"', pattern, True)
        True
    """
    if is_workflow_noise_commit(subject):
        return True
    if allow_revert and is_release_semantic_commit(subject):
        return True
    return pattern.match(subject) is not None


def find_invalid_subjects(
    subjects: list[str], pattern: re.Pattern[str], allow_revert: bool
) -> list[str]:
    """Return the subjects that fail validation, in order.

    Example:
        >>> pattern = build_conventional_pattern(("feat",))
        >>> find_invalid_subjects(
        ...     ["feat: ok", "bad message"], pattern, False)
        ['bad message']
    """
    return [
        subject
        for subject in subjects
        if not is_valid_subject(subject, pattern, allow_revert)
    ]


def read_commit_subjects(base_ref: str, head_ref: str) -> list[str]:
    """Return commit subject lines in ``base_ref..head_ref``."""
    revision_range = f"{base_ref}..{head_ref}"
    completed_process = subprocess.run(
        ["git", "log", "--format=%s", revision_range],
        capture_output=True,
        text=True,
        check=True,
    )
    return completed_process.stdout.splitlines()


def collect_subjects(
    messages: list[str], base_ref: str | None, head_ref: str
) -> list[str]:
    """Return subjects from explicit messages or a git range."""
    if messages:
        return messages
    if base_ref is None:
        raise ValueError("provide --message or --base for the commit range")
    return read_commit_subjects(base_ref, head_ref)


def report_result(
    invalid_subjects: list[str], allowed_types: tuple[str, ...]
) -> None:
    """Print a pass line, or the invalid subjects to stderr."""
    if not invalid_subjects:
        print("All commit messages use an allowed type.")
        return
    print("Invalid commit message(s):", file=sys.stderr)
    for subject in invalid_subjects:
        print(f"  - {subject}", file=sys.stderr)
    print(f"Allowed types: {', '.join(allowed_types)}", file=sys.stderr)


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    """Parse command-line arguments for the validator."""
    parser = argparse.ArgumentParser(description="Validate commit messages.")
    parser.add_argument("--config", default="release-please-config.json")
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--message", action="append", default=[])
    parser.add_argument("--allow-revert-commits", action="store_true")
    return parser.parse_args(argv)


# Failures the validator reports as its own error (exit code 2), as
# opposed to an invalid commit message (exit code 1).
VALIDATOR_ERRORS = (
    ValueError,
    OSError,
    json.JSONDecodeError,
    subprocess.CalledProcessError,
)


def validate_commit_subjects(
    config_path: str,
    messages: list[str],
    base_ref: str | None,
    head_ref: str,
    allow_revert: bool,
) -> int:
    """Check subjects against the config's types; return exit code
    0/1."""
    allowed_types = load_allowed_types(config_path)
    subjects = collect_subjects(messages, base_ref, head_ref)
    pattern = build_conventional_pattern(allowed_types)
    invalid_subjects = find_invalid_subjects(subjects, pattern, allow_revert)
    report_result(invalid_subjects, allowed_types)
    return 1 if invalid_subjects else 0


def main(argv: list[str] | None = None) -> int:
    """Validate commit messages and return a process exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    try:
        return validate_commit_subjects(
            arguments.config,
            arguments.message,
            arguments.base,
            arguments.head,
            arguments.allow_revert_commits,
        )
    except VALIDATOR_ERRORS as error:
        print(f"commit validator error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
