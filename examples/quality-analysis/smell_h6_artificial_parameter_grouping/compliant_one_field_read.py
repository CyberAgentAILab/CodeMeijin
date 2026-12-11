"""SMELL-H6 compliant counterpart: take only the field it reads.

Applies T13 (partial object usage fix): the signature names the one
value the function depends on, and the caller passes
`profile.display_name`.
"""

from typing import NamedTuple


class UserProfile(NamedTuple):
    user_id: str
    email: str
    display_name: str
    avatar_url: str


def welcome_message(display_name: str) -> str:
    return f"Welcome, {display_name}!"
