"""SMELL-C4 violation: a bare call body is also pure delegation.

A delegator does not need a `return` — `announce_registration`'s body
is the single statement `print_registration_banner(name)`, which still
just forwards the call. See `compliant_bare_call_delegator.py`.
"""


def register_attendee(name: str, roster: list[str]) -> int:
    roster.append(name)
    announce_registration(name)
    return len(roster)


def announce_registration(name: str) -> None:
    print_registration_banner(name)


def print_registration_banner(name: str) -> None:
    banner = f"*** {name} registered ***"
    print(banner)
