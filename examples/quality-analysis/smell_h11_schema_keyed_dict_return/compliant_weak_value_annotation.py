"""SMELL-H11 compliant counterpart: the schema becomes a record type.

Applies T17 (schema-keyed dict to record conversion): the three fields
move into a `NamedTuple`, so the signature is the contract and every
field access is type-checked.
"""

from typing import NamedTuple


class EndpointSettings(NamedTuple):
    base_url: str
    timeout: int
    retry_count: int


def endpoint_settings(host: str, port: int, timeout: int) -> EndpointSettings:
    return EndpointSettings(f"{host}:{port}", timeout, retry_count=3)
