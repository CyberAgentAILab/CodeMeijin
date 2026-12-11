"""Refuse a source file the checker cannot parse before it runs."""

from __future__ import annotations

import ast
from pathlib import Path

from python_quality_analysis.argument_rejection import RejectedArgument


def require_parsable_files(files: list[str]) -> list[str]:
    """Return the files when each one parses, or raise RejectedArgument.

    Exit status 1 means "violations found". An exception that escapes
    ``main`` also exits with 1, so a file that does not parse would
    look like a report to a caller that reads the status. Each file is
    therefore parsed up front and a failure is reported as a bad
    argument, the way an invalid ``--config`` is.

    The detectors parse each file again. Parsing is cheap next to the
    call-graph analysis, and the check stays in one place instead of in
    every detector.

    The file is read as UTF-8, the encoding every detector reads it
    with, so a file this accepts is one the detectors can read.

    Example:
        >>> import tempfile
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     clean = Path(directory, "clean.py")
        ...     _ = clean.write_text("value = 1\\n")
        ...     require_parsable_files([str(clean)]) == [str(clean)]
        True
    """
    for file_path in files:
        try:
            source = Path(file_path).read_text(encoding="utf-8")
            ast.parse(source, filename=file_path)
        except (SyntaxError, UnicodeDecodeError, OSError) as failure:
            # The class name says which kind of failure it is: the text
            # of a UnicodeDecodeError names no file and no "encoding".
            reason = f"{type(failure).__name__}: {failure}"
            raise RejectedArgument(f"{file_path}: {reason}") from failure
    return files
