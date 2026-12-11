"""SMELL-H1 compliant counterpart: split by responsibility.

Applies T14 (function decomposition by responsibility): credentials and
profile are built by separate three-parameter functions, and assembling
them takes two.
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


def build_account_credentials(
    username: str, email: str, password: str
) -> AccountCredentials:
    return AccountCredentials(username, email, password)


def build_account_profile(
    first_name: str, last_name: str, birth_year: int
) -> AccountProfile:
    return AccountProfile(first_name, last_name, birth_year)


def assemble_user_account(
    credentials: AccountCredentials, profile: AccountProfile
) -> UserAccount:
    return UserAccount(credentials, profile)
