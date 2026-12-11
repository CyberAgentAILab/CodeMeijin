"""Invoke the checker and collect feedback for a post-edit hook."""

from collections.abc import Iterator
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from io import BytesIO, TextIOWrapper
from traceback import format_exc
from typing import NamedTuple

from python_quality_analysis.argument_rejection import (
    REJECTED_ARGUMENT_EXIT_CODE,
    RejectedArgument,
    rejection_report,
)

_DIAGNOSTIC_ENCODING = "utf-8"


class _HookFeedback(NamedTuple):
    report: str
    is_rejected: bool = False


@contextmanager
def _capture_checker_output() -> Iterator[tuple[BytesIO, BytesIO]]:
    stdout, stderr = BytesIO(), BytesIO()
    # Tyro uses the stream encoding to select its diagnostic glyphs.
    with (
        TextIOWrapper(
            stdout, _DIAGNOSTIC_ENCODING, write_through=True
        ) as stdout_text,
        TextIOWrapper(
            stderr, _DIAGNOSTIC_ENCODING, write_through=True
        ) as stderr_text,
        redirect_stdout(stdout_text),
        redirect_stderr(stderr_text),
    ):
        yield stdout, stderr


def _checker_feedback(
    file_paths: list[str], project_root: str, checker_arguments: list[str]
) -> _HookFeedback:
    with _capture_checker_output() as (stdout, stderr):
        # Loading bundled checker files can fail before analysis.
        from python_quality_analysis import check_quality

        try:
            settings = check_quality.parse_arguments(
                [
                    *file_paths,
                    "--project-root",
                    project_root,
                    *checker_arguments,
                ],
                program_name=check_quality.__file__,
            )
        except SystemExit as parser_exit:
            diagnostic = stdout.getvalue() or stderr.getvalue()
            return _HookFeedback(
                diagnostic.decode(_DIAGNOSTIC_ENCODING),
                parser_exit.code == REJECTED_ARGUMENT_EXIT_CODE,
            )
        records = check_quality.collect_quality_records(settings)
    if not records:
        return _HookFeedback("")
    return _HookFeedback(
        check_quality.report_text(records, settings.format) + "\n"
    )


def _check_files(
    file_paths: list[str], project_root: str, checker_arguments: list[str]
) -> _HookFeedback:
    try:
        return _checker_feedback(file_paths, project_root, checker_arguments)
    except RejectedArgument as rejection:
        return _HookFeedback(rejection_report(rejection), is_rejected=True)
    except Exception:
        # The hook protocol delivers a checker traceback as feedback.
        return _HookFeedback(format_exc())


def quality_report(
    file_paths: list[str], project_root: str, checker_arguments: list[str]
) -> str:
    """Return checker feedback, retrying files if the batch is rejected.

    Example:
        >>> quality_report([], ".", [])
        ''
    """
    if not file_paths:
        return ""
    result = _check_files(file_paths, project_root, checker_arguments)
    if not result.is_rejected or len(file_paths) == 1:
        return result.report
    reports = [
        _check_files([path], project_root, checker_arguments).report
        for path in file_paths
    ]
    return "\n".join(report for report in reports if report)
