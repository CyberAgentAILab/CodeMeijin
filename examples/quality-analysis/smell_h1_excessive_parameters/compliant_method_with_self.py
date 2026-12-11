"""SMELL-H1 compliant counterpart: configuration split by concern.

Applies T14 (function decomposition by responsibility): endpoint
addressing and option formatting are separate operations, each well
under the five-parameter threshold (`self` excluded). The only member,
`scheme`, is set once at construction and never mutated; the option
formatters need no member at all, so they live outside the class.
"""


class ApiClient:
    def __init__(self, scheme: str) -> None:
        self.scheme = scheme

    def endpoint_url(self, host: str, port: int) -> str:
        return f"{self.scheme}://{host}:{port}"


def retry_options(timeout: int, retry_count: int) -> str:
    return f"timeout={timeout}&retry_count={retry_count}"


def security_options(use_tls: bool, cert_path: str) -> str:
    return f"use_tls={use_tls}&cert_path={cert_path}"
