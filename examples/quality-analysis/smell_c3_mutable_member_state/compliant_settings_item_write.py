"""SMELL-C3 compliant counterpart: settings built once, never mutated.

Applies T5 (member variable elimination): each concern's settings are
returned as an immutable ``NamedTuple``, so there is no instance state
at all and every function is a pure mapping from its arguments to its
result — the state space is exactly the named, typed fields.
"""

from typing import NamedTuple


class EndpointSettings(NamedTuple):
    base_url: str
    timeout: int
    retry_count: int


class SecuritySettings(NamedTuple):
    use_tls: bool
    cert_path: str


def endpoint_settings(
    host: str, port: int, timeout: int, retry_count: int
) -> EndpointSettings:
    return EndpointSettings(f"{host}:{port}", timeout, retry_count)


def security_settings(use_tls: bool, cert_path: str) -> SecuritySettings:
    return SecuritySettings(use_tls, cert_path)
