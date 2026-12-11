"""SMELL-H8 compliant counterpart: one function for each output.

Applies T10 (control flag removal): the caller picks the function by
name, so the call site says which output it wants.
"""

PREVIEW_LENGTH = 100


def render_article_preview(text: str) -> str:
    return f"<aside>{text[:PREVIEW_LENGTH]}</aside>"


def render_full_article(text: str) -> str:
    return f"<article>{text}</article>"
