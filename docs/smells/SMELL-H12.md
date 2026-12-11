<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H12: Tautological Test (Oracle from the Implementation)

**Severity:** HIGH — Fix before merging.

**Trigger:** A test's expected value is copied from, or computed by running, the implementation under test, or it is a golden value no human approved as a specification.

**How to fix:** Derive the expected value from a source independent of the implementation: a reviewed decision table, a property, a contract or a reference model.

A metamorphic relation also serves as an independent oracle. A snapshot is legitimate *only* when a human approved its initial values as specification.

```python
# VIOLATION — the expected value is produced by the code under test.
# This block runs GREEN, which is exactly the danger: it can never fail.
def render(user_name):
    return f"Hi {user_name}"          # imagine this greeting is wrong

expected = render("Ada")              # the implementation IS the oracle
assert render("Ada") == expected      # passes for any implementation, bugs included
```

```python
# GOOD — the expected value is an independent, human-approved constant
def render(user_name):
    return f"Hello, {user_name}"

assert render("Ada") == "Hello, Ada"  # oracle written from the spec, not the code
```

**Why it's harmful:** The test cannot fail for a wrong implementation, because whatever the implementation does becomes the definition of "correct." It certifies bugs instead of catching them and gives false confidence during refactoring. In AI-assisted work the risk compounds: when one context writes both the implementation and its test, both encode the same misunderstanding and "agree to be wrong."

**Guideline:** [Specification SSoT](../principles/specification_ssot.md) — related: [Testing Principles](../principles/testing.md#where-expected-values-come-from-test-oracles), [SMELL-H13](SMELL-H13.md)
