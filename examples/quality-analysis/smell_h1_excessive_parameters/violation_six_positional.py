"""SMELL-H1 violation: six positional parameters on one function.

`create_user_account` mixes two responsibilities (credentials and
profile), which is what forces the wide signature. See
`compliant_six_positional.py` for the split (T14).
"""

from typing import NamedTuple


class AccountCredentials(NamedTuple):
    username: str
    email: str
    password: str


class AccountProfile(NamedTuple):
    first_name: str
    last_name: str
    birth_year: int


class UserAccount(NamedTuple):
    credentials: AccountCredentials
    profile: AccountProfile


def create_user_account(
    username: str,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    birth_year: int,
) -> UserAccount:
    credentials = AccountCredentials(username, email, password)
    profile = AccountProfile(first_name, last_name, birth_year)
    return UserAccount(credentials, profile)
