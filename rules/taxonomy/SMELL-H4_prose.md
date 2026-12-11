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
