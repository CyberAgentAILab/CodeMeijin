<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H7: Exception Swallowing

**Severity:** HIGH — Fix before merging.

**Trigger:** A block catching a broad exception type either does nothing or only logs the error without re-raising, so execution continues in an undefined state.

**How to fix:** Catch specific exception types; where a broad catch is needed for logging, re-raise the error afterwards.

Specific types are, for example, `ValueError` and `FileNotFoundError`. A broad catch belongs only at an application boundary.

The block is `try/except` in Python and `try/catch` in TypeScript, and doing nothing means a bare `pass`.

```python
def load_config(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:           # ← VIOLATION: broad catch
        print("Failed to load") # ← VIOLATION: execution continues; return value is None


import json
import os
import tempfile
with tempfile.TemporaryDirectory() as directory:
    config_path = os.path.join(directory, "config.json")
    with open(config_path, "w") as config_file:
        config_file.write('{"debug": true}')
    assert load_config(config_path) == {"debug": True}
assert load_config("/nonexistent/path/config.json") is None
```

**Note:** Top-level handlers (web framework middleware, CLI entry points) that catch all exceptions and return a structured error response are not violations — they are handling the exception at the correct application boundary.

**Why it's harmful:** The program continues running after an error with no valid return value, making the root cause impossible to debug. Silent failures propagate far from their origin.
