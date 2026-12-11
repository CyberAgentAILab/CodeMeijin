"""Rule IDs that are never in the registry, for tests that need one.

A test that needs an unknown rule, or a well-formed ID whose meaning
does not matter, builds it here. The literal in the test is only the
suffix, such as ``"Z9"``, so a search for ``fake_smell_id`` lists every
fake, and a scan for written-out rule IDs never mistakes a fake for a
copy of the registry.
``tests/documentation_architecture/test_rule_id_enumerations.py`` checks
that no fake a test builds is a real ID.
"""


def fake_smell_id(suffix: str) -> str:
    """Return a smell ID the registry never holds, such as
    ``SMELL-Z9``.

    Example:
        >>> fake_smell_id("Z9") == "SMELL-" + "Z9"
        True
    """
    return f"SMELL-{suffix}"


def fake_transformation_id(number: str) -> str:
    """Return a transformation ID the registry never holds, such as
    ``T99``.

    Example:
        >>> fake_transformation_id("99") == "T" + "99"
        True
    """
    return f"T{number}"
