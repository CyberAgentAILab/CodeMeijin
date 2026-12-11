"""Filesystem path handling shared by the detectors and their CLIs."""

from __future__ import annotations

from pathlib import Path, PurePath

from python_quality_analysis.duplicate_removal import deduplicate_by_key


def at_least_one_path(*paths: str) -> list[str]:
    """Return the given paths, rejecting an empty list.

    A CLI declares its file argument through this function so that "one
    or more files" is part of the argument's type rather than a check
    somebody has to remember to write in ``main``. A variable-length
    positional is otherwise satisfied by no arguments at all, which
    would turn "I forgot to pass the files" into a silent clean report.

    Example:
        >>> at_least_one_path("pkg/mod.py", "pkg/other.py")
        ['pkg/mod.py', 'pkg/other.py']
        >>> at_least_one_path()
        Traceback (most recent call last):
        ValueError: expected at least one Python file
    """
    if not paths:
        raise ValueError("expected at least one Python file")
    return list(paths)


def resolve_path(path_string: str) -> str:
    """Resolve a path string to an absolute, normalized path string.

    Example:
        >>> resolve_path("/tmp/../tmp/example.py")
        '/tmp/example.py'
    """
    return str(Path(path_string).resolve())


def relative_path(file_path: str, project_root: str) -> str:
    """Return file_path relative to project_root, or file_path if not
    under root.

    Example:
        >>> relative_path("/proj/pkg/mod.py", "/proj")
        'pkg/mod.py'
    """
    try:
        return str(
            Path(file_path).resolve().relative_to(Path(project_root).resolve())
        )
    except ValueError:
        return file_path


def python_files_under(directory: str) -> list[str]:
    """Every ``*.py`` file in a directory tree, in a stable sorted
    order.

    Sorted because the report lists violations in the order the files
    were analyzed, and a run whose output moves between invocations
    cannot be diffed against a previous one.
    """
    return sorted(str(path) for path in Path(directory).rglob("*.py"))


def files_named_by(path_argument: str) -> list[str]:
    """The files one positional path argument stands for.

    A directory stands for every ``*.py`` file under it. Anything else
    stands for itself, so an explicitly named file is analyzed whatever
    it is called and a path that does not exist still reaches the
    detectors, which report it as the error it is rather than dropping
    it silently.

    Example:
        >>> files_named_by("pkg/mod.py")
        ['pkg/mod.py']
    """
    if Path(path_argument).is_dir():
        return python_files_under(path_argument)
    return [path_argument]


def path_with_ancestors(file_path: str) -> list[str]:
    """The path itself, then each directory above it, nearest first.

    Example:
        >>> path_with_ancestors(  # doctest: +NORMALIZE_WHITESPACE
        ...     "examples/quality-analysis/violation_c1.py")
        ['examples/quality-analysis/violation_c1.py',
         'examples/quality-analysis', 'examples']
        >>> path_with_ancestors("module.py")
        ['module.py']
    """
    path = PurePath(file_path)
    enclosing_directories = [str(parent) for parent in path.parents]
    return [str(path)] + [
        directory
        for directory in enclosing_directories
        if directory not in (".", path.anchor)
    ]


def is_excluded_path(file_path: str, exclude_patterns: list[str]) -> bool:
    """Whether any exclude pattern matches the path or a directory above
    it.

    A pattern that names a directory excludes what is under it, so
    ``examples`` and ``examples/**`` both skip a file inside
    ``examples/`` — the behaviour ``flake8`` and ``mypy`` give their own
    exclude settings. Patterns are whole-path globs: ``**`` spans any
    number of directories, and a pattern has to match a complete path,
    not a suffix of one.

    Example:
        >>> is_excluded_path("examples/violation_c1.py", ["examples"])
        True
        >>> is_excluded_path(
        ...     "examples/nested/violation_c1.py", ["examples/**"])
        True
        >>> is_excluded_path("src/check_quality.py", ["examples/**"])
        False
        >>> is_excluded_path(
        ...     "src/generated_client.py", ["src/generated_*.py"])
        True
        >>> is_excluded_path("src/check_quality.py", [])
        False
    """
    return any(
        PurePath(candidate).full_match(pattern)
        for candidate in path_with_ancestors(file_path)
        for pattern in exclude_patterns
    )


def selected_python_files(
    path_arguments: list[str], exclude_patterns: list[str], project_root: str
) -> list[str]:
    """The files to analyze: each argument expanded, then excluded paths
    dropped.

    Exclusion is judged on the path relative to ``project_root``, so one
    pattern means the same thing whether the argument was ``.``, an
    absolute path, or a directory named from somewhere else in the
    filesystem.

    Overlapping arguments name one file more than once — ``.`` and
    ``src`` both reach ``src/module.py``, and a hand-typed
    ``./src/module.py`` reaches it under a third spelling. Each entry
    costs a whole analysis, because the single-file detectors read and
    parse the file themselves rather than through the shared cache, so
    the duplicates go here, where that work is avoided, rather than to
    the report, which drops the repeated findings only after paying for
    them. Identity is where a path points, not how it reads.
    """
    named_files = [
        file_path
        for path_argument in path_arguments
        for file_path in files_named_by(path_argument)
    ]
    included_files = [
        file_path
        for file_path in named_files
        if not is_excluded_path(
            relative_path(file_path, project_root), exclude_patterns
        )
    ]
    return deduplicate_by_key(included_files, resolve_path)
