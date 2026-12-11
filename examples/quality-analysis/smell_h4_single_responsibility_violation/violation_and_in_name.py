"""SMELL-H4 violation: a function name joins two jobs with "and".

`validate_and_normalize_email` rejects an address and also rewrites it,
so neither job can be called or tested alone. See
`compliant_and_in_name.py` for one function per job (T1).
"""


def validate_and_normalize_email(email: str) -> str:
    if "@" not in email:
        raise ValueError(f"not an email address: {email!r}")
    return email.strip().lower()
