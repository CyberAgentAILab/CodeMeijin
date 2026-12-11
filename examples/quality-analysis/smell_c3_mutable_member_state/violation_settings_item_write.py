"""SMELL-C3 violation: item assignment into a member dict.

``ApiClient`` appears to have a single member, but ``settings`` is a
``dict[str, object]`` written by both configure methods — in effect an
unbounded set of state variables whose keys depend on which methods ran
before. Assignment never targets ``self.settings`` itself, yet every
item write mutates instance state just the same. See
``compliant_settings_item_write.py``.
"""


class ApiClient:
    def __init__(self) -> None:
        self.settings: dict[str, object] = {}

    def configure_endpoint(
        self, host: str, port: int, timeout: int, retry_count: int
    ) -> None:
        self.settings["base_url"] = f"{host}:{port}"
        self.settings["timeout"] = timeout
        self.settings["retry_count"] = retry_count

    def configure_security(self, use_tls: bool, cert_path: str) -> None:
        self.settings["use_tls"] = use_tls
        self.settings["cert_path"] = cert_path
