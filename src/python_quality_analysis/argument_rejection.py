"""Describe an unusable checker input at its reporting boundary."""

from __future__ import annotations

import sys
from typing import NoReturn

# Scripts read 2 as "invoked wrongly" and 1 as "violations found".
REJECTED_ARGUMENT_EXIT_CODE = 2
REJECTION_PREFIX = "error: "


class RejectedArgument(Exception):
    """A checker input that prevents analysis."""


def rejection_report(rejection: Exception) -> str:
    """Format a diagnostic for a rejected argument.

    Example:
        >>> rejection_report(RejectedArgument("config.json: invalid"))
        'error: config.json: invalid\\n'
    """
    return f"{REJECTION_PREFIX}{rejection}\n"


def exit_on_a_rejected_argument(rejection: Exception) -> NoReturn:
    """Report a bad configuration argument on stderr and exit with
    status 2.

    An unreadable or invalid configuration file is a bad *argument*, so
    it is reported the way a misspelled flag is — one line on stderr and
    status 2 — rather than as a traceback out of ``main``. The scripts
    that run these commands already treat 2 as "you invoked me wrongly"
    and 1 as "I found violations".

    Example:
        >>> exit_on_a_rejected_argument(ValueError("a.json: bad"))
        Traceback (most recent call last):
        SystemExit: 2
    """
    sys.stderr.write(rejection_report(rejection))
    raise SystemExit(REJECTED_ARGUMENT_EXIT_CODE) from rejection
