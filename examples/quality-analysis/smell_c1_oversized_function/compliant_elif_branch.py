"""SMELL-C1 compliant counterpart: the chain is data, the box is a
utility.

Applies T1 (long function decomposition) twice over. The three-way
choice tests one value against constants, so a mapping expresses it and
the `elif` disappears with the branches; the border-and-padding
arithmetic becomes a utility of its own. What is left is an orchestrator
of three steps whose data flow is visible without leaving the function.
"""

_LEVEL_PREFIXES: dict[str, str] = {"critical": "!!!", "warning": "!"}


def prefix_for_level(level: str) -> str:
    return _LEVEL_PREFIXES.get(level, "-")


def box_in_rule(text: str) -> str:
    boxed = f"| {text.ljust(72)} |"
    border = "-" * len(boxed)
    return "\n".join([border, boxed, border])


def format_alert(level: str, message: str) -> str:
    prefix = prefix_for_level(level)
    stamped = f"{prefix} {message}".strip()
    return box_in_rule(stamped)
