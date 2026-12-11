"""SMELL-H1 violation: `self` is excluded, the other six still count.

`ApiClient.connection_url` has seven names in its signature, but the
detector excludes the receiver (`self`/`cls`) and counts six — one over
the threshold of five. The only member, `scheme`, is set once at
construction, so this file stays clear of SMELL-C3. See
`compliant_method_with_self.py`.
"""


class ApiClient:
    def __init__(self, scheme: str) -> None:
        self.scheme = scheme

    def connection_url(
        self,
        host: str,
        port: int,
        timeout: int,
        retry_count: int,
        use_tls: bool,
        cert_path: str,
    ) -> str:
        options = (
            f"timeout={timeout}&retry_count={retry_count}"
            f"&use_tls={use_tls}&cert_path={cert_path}"
        )
        return f"{self.scheme}://{host}:{port}?{options}"
