# Python Module Naming

The semantic naming philosophy, the naming test, generic-name anti-patterns, and the redundant-prefix rule are language-agnostic: see [Module Naming Principles](../../principles/module_naming.md).

For Python, module filenames use `snake_case` (with the `.py` extension). The examples below apply the shared principles with Python conventions.

**Good module names (directory provides domain context):**

```text
# Payment domain (directory: src/payment_processing/)
stripe_processor.py            # No redundant "payment_" prefix
validation.py                  # Directory context provides domain
refund_handler.py              # Clean, specific purpose

# User domain (directory: src/user_management/)
profile_manager.py             # No redundant "user_" prefix
authentication.py              # Directory context is clear
permission_checker.py          # Specific responsibility

# Configuration domain (directory: src/configuration/)
database_settings.py           # No redundant "config_" prefix
api_endpoints.py               # Directory provides context
feature_flags.py               # Clean, descriptive name
```

**Anti-pattern examples (redundant naming):**

```text
# AVOID: redundant prefixes when directory provides context
src/configuration/config_loader.py           # redundant "config_"
src/user_management/user_profile.py          # redundant "user_"
src/payment_processing/payment_stripe.py     # redundant "payment_"

# PREFER: let directory provide context
src/configuration/loader.py                  # clear and concise
src/user_management/profile.py               # directory provides context
src/payment_processing/stripe_integration.py # specific without redundancy
```

## Naming Conflict Resolution

- **Similar names indicate similar purposes** - if modules have similar names, they should either be merged or have more distinguishable names
- **Name conflicts signal architectural issues** - overlapping responsibilities, unnecessary fragmentation, or insufficient naming specificity
- **Use naming as a quality check** - similar names that can't be merged often reveal the need to refine separation logic
