"""SMELL-H2 violation: a case is one level, and what nests inside it
counts.

match (1) -> if (2) -> for (3). The cases are alternatives tested
against one shared subject, so each case body is entered at the match's
single level however many cases precede it — unlike an `elif` chain,
where each branch also carries the earlier tests' negations. What sits
inside a case body still counts from there. See
`compliant_match_case.py` (T3).
"""


def summarize_command(
    command: str, arguments: list[str], verbose: bool
) -> str:
    match command:
        case "sync":
            if verbose:
                for argument in arguments:
                    print(f"sync argument: {argument}")
            return "synced"
        case _:
            return "ignored"
