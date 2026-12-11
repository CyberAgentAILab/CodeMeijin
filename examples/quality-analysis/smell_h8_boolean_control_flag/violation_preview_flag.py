"""SMELL-H8 violation: a boolean argument picks one of two outputs.

`render_article(text, True)` does not say what `True` means, and the two
branches share no code. See `compliant_preview_flag.py` for the two
named functions (T10).
"""

PREVIEW_LENGTH = 100


def render_article(text: str, is_preview: bool) -> str:
    if is_preview:
        return f"<aside>{text[:PREVIEW_LENGTH]}</aside>"
    return f"<article>{text}</article>"
