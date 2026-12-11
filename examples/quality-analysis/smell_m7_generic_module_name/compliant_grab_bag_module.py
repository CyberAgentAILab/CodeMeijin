"""SMELL-M7 compliant counterpart: it stands for `price_formatting.py`.

The grab-bag module is split by what each function is about, and each
piece is named for that. This module holds the money formatting; the URL
and retry functions go to `url_slugs.py` and `retry_backoff.py`.
"""


def format_price(amount_in_cents: int) -> str:
    return f"${amount_in_cents / 100:.2f}"


def format_price_range(lowest_in_cents: int, highest_in_cents: int) -> str:
    return f"{format_price(lowest_in_cents)}-{format_price(highest_in_cents)}"
