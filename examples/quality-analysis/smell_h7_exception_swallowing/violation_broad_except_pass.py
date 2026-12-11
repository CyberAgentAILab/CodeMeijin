"""SMELL-H7 violation: a broad handler only logs, and execution goes on.

`read_port` catches `Exception`, writes a warning and returns `None`,
so a missing file, a permission error and a typo in the code all reach
a caller that asked for a port as "no port". See
`compliant_broad_except_pass.py` for the narrow handler.
"""

import json
import logging
from pathlib import Path


def read_port(settings_path: Path) -> int | None:
    try:
        settings = json.loads(settings_path.read_text())
        return int(settings["port"])
    except Exception:
        logging.warning("could not read %s", settings_path)
        return None
