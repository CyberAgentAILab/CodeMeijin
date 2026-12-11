"""SMELL-H12 compliant counterpart: the spec supplies the answer.

The specification says a greeting reads "Hello, <name>", so the test
states that text as a literal, and an implementation that prints
anything else fails it.
"""


def greeting(name: str) -> str:
    return f"Hello, {name}"


def test_greeting_names_the_user() -> None:
    assert greeting("Ada") == "Hello, Ada"
