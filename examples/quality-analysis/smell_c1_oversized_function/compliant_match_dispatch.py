"""SMELL-C1 compliant counterpart: alternation patterns collapse the
cases.

The signals fall into three families, and an alternation pattern lets
one `case` body serve a whole family. That takes `describe_signal` to
five steps — the `match` and four case bodies — because the count
follows the bodies rather than the patterns: naming ten signals across
four cases costs the same as naming one.
"""


def describe_signal(signal_name: str) -> str:
    match signal_name:
        case "SIGHUP" | "SIGINT" | "SIGQUIT" | "SIGTERM" | "SIGKILL":
            return "termination request"
        case "SIGSEGV" | "SIGBUS" | "SIGFPE":
            return "fault"
        case "SIGSTOP" | "SIGCONT":
            return "job control"
        case _:
            return "unknown signal"
