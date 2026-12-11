"""SMELL-H6 violation: a function takes a record and reads one field.

`welcome_message` declares that it needs a `UserProfile`, but it uses
only `display_name`, so a caller must build four fields to pass one. See
`compliant_one_field_read.py` for the narrowed signature (T13).
"""

from typing import NamedTuple


class UserProfile(NamedTuple):
    user_id: str
    email: str
    display_name: str
    avatar_url: str


def welcome_message(profile: UserProfile) -> str:
    return f"Welcome, {profile.display_name}!"
