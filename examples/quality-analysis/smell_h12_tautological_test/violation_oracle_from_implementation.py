"""SMELL-H12 violation: the test asks the implementation for its answer.

`expected` is whatever `greeting` returns, so the assertion compares the
function with itself and passes for every implementation, the wrong
greeting included. See `compliant_oracle_from_implementation.py` for an
expected value written from the specification.
"""


def greeting(name: str) -> str:
    return f"Hi {name}"


def test_greeting_names_the_user() -> None:
    expected = greeting("Ada")
    assert greeting("Ada") == expected
