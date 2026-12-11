"""SMELL-H2 compliant counterpart: the loop moves out of the case body.

Applies T3 (deep nesting flattening): printing the arguments is a
distinct responsibility with its own name, so the case body keeps only
the decision that belongs to it — match (1) -> if (2).
"""


def print_sync_arguments(arguments: list[str]) -> None:
    for argument in arguments:
        print(f"sync argument: {argument}")


def summarize_command(
    command: str, arguments: list[str], verbose: bool
) -> str:
    match command:
        case "sync":
            if verbose:
                print_sync_arguments(arguments)
            return "synced"
        case _:
            return "ignored"
