"""SMELL-M5 violation: a generic verb names no operation.

`process_text` could split, strip, replace or translate; a reader must
open the body to learn that it collapses runs of whitespace. See
`compliant_process_prefix.py` for the name that states the operation.
"""


def process_text(text: str) -> str:
    return " ".join(text.split())
