"""SMELL-M4 violation: a bare string and a bare number in the logic.

`"active"` hides which other statuses exist, and `86400` hides that it
is one day in seconds. See `compliant_status_and_duration.py` for the
enum and the named constant (T11).
"""


def session_expiry(status: str, started_at: float) -> float | None:
    if status == "active":
        return started_at + 86400
    return None
