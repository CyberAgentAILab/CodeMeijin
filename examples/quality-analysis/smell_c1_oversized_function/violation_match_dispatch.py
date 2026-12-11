"""SMELL-C1 violation: a `case` header is free, its body is not.

`describe_signal` costs one step for the `match` itself and one for each
`case` body — eleven bodies — so it holds twelve against a limit of ten.
The `case` headers charge nothing: they open clauses of the `match`
rather than steps of their own, the same as `else`, `except`, and
`finally`. Nesting is not what is wrong here: every case charges its one
level against one shared subject, so SMELL-H2 sees a depth of 1 however
many cases are added. See `compliant_match_dispatch.py`.
"""


def describe_signal(signal_name: str) -> str:
    match signal_name:
        case "SIGHUP":
            return "terminal hangup"
        case "SIGINT":
            return "keyboard interrupt"
        case "SIGQUIT":
            return "quit from keyboard"
        case "SIGTERM":
            return "termination request"
        case "SIGKILL":
            return "uncatchable kill"
        case "SIGSEGV":
            return "invalid memory reference"
        case "SIGBUS":
            return "bad memory access"
        case "SIGFPE":
            return "arithmetic fault"
        case "SIGSTOP":
            return "stop the process"
        case "SIGCONT":
            return "continue the process"
        case _:
            return "unknown signal"
