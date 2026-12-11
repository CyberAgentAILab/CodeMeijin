"""SMELL-C1 compliant counterpart: branch table replaces the chain.

Applies T1 via a dispatch table: the code-to-description mapping is
data, not control flow, so a dict lookup expresses it in one step, and
adding a code costs a row rather than two more statements.
"""

_STATUS_DESCRIPTIONS: dict[int, str] = {
    200: "OK",
    201: "Created",
    400: "Bad Request",
    404: "Not Found",
    500: "Internal Server Error",
}


def describe_http_status(status_code: int) -> str:
    return _STATUS_DESCRIPTIONS.get(status_code, "Unknown Status")
