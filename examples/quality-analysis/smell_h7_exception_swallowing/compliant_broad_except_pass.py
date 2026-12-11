"""SMELL-H7 compliant counterpart: catch only what a default fits.

An absent settings file is the one case a default port answers, so only
`FileNotFoundError` is caught; every other error reaches the caller.
"""

import json
from pathlib import Path

DEFAULT_PORT = 8080


def read_port(settings_path: Path) -> int:
    try:
        settings_text = settings_path.read_text()
    except FileNotFoundError:
        return DEFAULT_PORT
    return int(json.loads(settings_text)["port"])
