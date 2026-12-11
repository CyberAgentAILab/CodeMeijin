"""SMELL-M7 violation: this file stands for a module named `utils.py`.

The corpus fixes every file's name to `violation_<variant>.py`, so the
name the rule judges is the one this docstring gives. A module called
`utils` admits any function, and these three share nothing but the
label: one formats money, one builds URLs, one computes a retry delay.
See `compliant_grab_bag_module.py` for the module that keeps one of them
under a name that says what it holds.
"""


def format_price(amount_in_cents: int) -> str:
    return f"${amount_in_cents / 100:.2f}"


def slugify_title(title: str) -> str:
    return "-".join(title.lower().split())


def retry_delay_seconds(attempt_count: int) -> int:
    return attempt_count * attempt_count
