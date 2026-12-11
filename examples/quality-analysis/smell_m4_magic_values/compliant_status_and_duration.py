"""SMELL-M4 compliant counterpart: an enum and a named constant.

Applies T11 (magic value extraction): the statuses are an enum, so a
typo fails at once, and the duration is a constant whose name says what
it is.
"""

from enum import Enum

SECONDS_PER_DAY = 24 * 60 * 60


class SessionStatus(Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


def session_expiry(status: SessionStatus, started_at: float) -> float | None:
    if status is SessionStatus.ACTIVE:
        return started_at + SECONDS_PER_DAY
    return None
