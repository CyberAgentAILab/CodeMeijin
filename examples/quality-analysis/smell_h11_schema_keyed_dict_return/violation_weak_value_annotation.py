"""SMELL-H11 violation: `dict[str, object]` return erases the value
shape.

The three fields of `endpoint_settings` are decided at code-time — a
schema — but the annotation reduces them to "a string retrieves
something". Callers must read this body to learn the keys and types,
and mypy cannot check a single field access. See
`compliant_weak_value_annotation.py` for the record rewrite (T17).
"""


def endpoint_settings(host: str, port: int, timeout: int) -> dict[str, object]:
    return {
        "base_url": f"{host}:{port}",
        "timeout": timeout,
        "retry_count": 3,
    }
