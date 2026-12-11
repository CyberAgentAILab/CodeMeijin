"""SMELL-C4 compliant counterpart: the forwarding function is removed.

Applies T4 (call chain flattening): `register_attendee` calls the
banner printer directly; two functions, each doing real work.
"""


def print_registration_banner(name: str) -> None:
    banner = f"*** {name} registered ***"
    print(banner)


def register_attendee(name: str, roster: list[str]) -> int:
    roster.append(name)
    print_registration_banner(name)
    return len(roster)
