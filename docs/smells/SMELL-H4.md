<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H4: Single Responsibility Violation

**Severity:** HIGH — Fix before merging.

**Trigger:** A function name contains `and`, or a function body holds several comment sections naming different phases.

**How to fix:** Extract each responsibility into its own function. See [T1: Long Function Decomposition](../transformations/T1.md).

<!-- not executed: requires an undefined database object -->
<!-- pytest.mark.skip -->
```python
def validate_and_save_user(user_data):  # ← "and" in name — VIOLATION
    # Phase 1: validate
    if not user_data.get('email'):
        raise ValueError("Missing email")
    # Phase 2: transform
    normalized = user_data['email'].lower()
    # Phase 3: save
    database.insert({'email': normalized})
```

**Why it's harmful:** Cannot test or reuse individual operations. A change to validation risks breaking saving. The function name cannot fully describe all three responsibilities.

**Guideline:** [Principle](../principles/function_design.md#single-responsibility-principle) — examples: [Python](../python/coding/function_design.md#follow-the-single-responsibility-principle) | [TypeScript](../typescript/coding/function_design.md#follow-the-single-responsibility-principle)
