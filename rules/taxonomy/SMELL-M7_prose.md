If the module holds unrelated code, split it first, then name each piece by its specific role.

```
# VIOLATION: names describe a category, not a purpose
src/shared/
src/utils/
observation/common.py
```

**Why it's harmful:** Generic names fail the [naming test](../principles/module_naming.md#the-naming-test) — unrelated code can always justify fitting under a broad label, so the name gives no signal about what belongs. A reader cannot determine what the module contains without opening it, and a new developer cannot decide where to put new code without reading everything first.

```
# FIXED: each name states exactly what it contains
src/configuration/
src/email_notifications/
observation/identity.py
```

**Guideline:** [Module Naming Guidelines](../principles/module_naming.md)
