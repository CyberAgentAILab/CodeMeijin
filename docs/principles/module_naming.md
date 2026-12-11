# Module Naming Principles

Directory and module names must communicate functionality clearly. These principles are language-agnostic; the language guidelines add filename-convention specifics (snake_case vs. camelCase) and link back here.

**SEMANTIC NAMING PRINCIPLES:**

- **Directories should reflect FUNCTIONALITY, not implementation details**
- **Use descriptive names that communicate purpose and domain**
- **Avoid generic dumping grounds that become catchalls for unrelated code**
- **Group modules by business domain or functional area, not technical concerns**

**Enforcement Rules:**

- **Any directory named with generic terms is a code smell** that should be refactored
- **Directory names must be self-documenting** - a new developer should understand the purpose immediately
- **Module names should be concrete and descriptive** of their specific functionality
- **Avoid organizational anti-patterns** that lead to poor code organization

## The Naming Test

A good directory or module name acts as an **implicit boundary**. Ask: *can a developer put unrelated code here without it feeling wrong by name alone?*

- `utils/` **fails**: database code, auth logic, string formatting, HTTP clients — all can "fit." The name pushes nothing back.
- `payment_processing/` **passes**: database migrations or logging utilities feel obviously out of place there.

**Why compound domain terms work:** When the primary word is a business/technical domain (`payment_`, `email_`, `user_`), it anchors scope. The secondary word (`_processing`, `_notifications`, `_migrations`) narrows to the specific activity within that domain. Unrelated code cannot enter without the name becoming a lie.

**The subtle trap — `payment_utils/`:** Adding a domain prefix to a vague suffix is better than `utils/` alone, but still suspect. "Utils for payment" invites catch-all behavior: any payment-related miscellany can justify going there. Both words should be specific.

## Directory Naming Anti-Patterns to Avoid

**Generic/Vague Names (Anti-patterns):**

- `shared/` - What functionality is shared? Configuration? Utilities? Business logic?
- `common/` - Common to what? Shared between which components?
- `utils/` - Utilities for what domain? Too broad and becomes dumping ground
- `misc/` - Miscellaneous is the opposite of organized code
- `helpers/` - Helper functions for what specific purpose?
- `lib/` - Library of what? What domain or functionality?
- `core/` - Core of what system? Too abstract
- `base/` - Base classes for what hierarchy?

**Semantic/Functional Names (Good patterns):**

- `configuration/` - Clear: handles application configuration
- `authentication/` - Clear: handles user authentication logic
- `user_management/` - Clear: manages user accounts and profiles
- `payment_processing/` - Clear: handles payment transactions
- `email_notifications/` - Clear: manages email notification system
- `database_migrations/` - Clear: handles database schema changes
- `api_integrations/` - Clear: manages external API connections

## Practical Example from Real Refactoring

**Before (Anti-pattern):**

```
src/shared/                    # Generic name - no clear purpose
├── config_loader             # 90% of files are config-related
├── config_defaults           #
├── config_validators         #
├── config_advanced           #
├── file_utils                # 10% unrelated file operations
└── misc_helpers              # Dumping ground
```

**After (Semantic organization):**

```
src/configuration/             # Clear functional purpose
├── config_loader             # Main configuration loading
├── config_defaults           # Default value management
└── validation/               # Organized validation logic
    ├── structure_validation        # No redundant "config_" prefix
    ├── section_validators          # Directory context provides meaning
    ├── advanced_validators         # Clean, concise naming
    └── system_validators           # Avoids redundancy

src/integration/               # Clear integration purpose
├── directory_operations      # File operations for integration
├── pipeline_manager          # Pipeline coordination
└── stage_executor            # Stage execution logic
```

## Individual Module Naming

**Descriptive Module Names:**

- **Use specific domain terms** - `email_validator` not `validator`
- **Include the action/purpose** - `user_authentication` not `auth`
- **Avoid abbreviations** - `database_connection` not `db_conn`
- **Be explicit about scope** - `payment_stripe_integration` for clarity
- **Avoid redundant prefixes** - `validation/structure_validation` not `validation/config_structure_validation`

**Naming Patterns:**

- **Action + Domain**: `data_validation`, `image_processing`, `report_generation`
- **Domain + Operations**: `phone_formatting`, `date_calculations`, `file_encryption`
- **Service + Purpose**: `database_connection`, `api_communication`, `cache_management`
- **Format + Type**: `json_serialization`, `csv_parsing`, `xml_transformation`

**Good Module Names (directory provides domain context):**

```
# Payment domain (directory: src/payment_processing/)
stripe_processor            # No redundant "payment_" prefix
validation                  # Directory context provides domain
refund_handler              # Clean, specific purpose

# User domain (directory: src/user_management/)
profile_manager             # No redundant "user_" prefix
authentication              # Directory context is clear
permission_checker          # Specific responsibility

# Configuration domain (directory: src/configuration/)
database_settings           # No redundant "config_" prefix
api_endpoints               # Directory provides context
feature_flags               # Clean, descriptive name
```

**Anti-pattern (Redundant Naming):**

```
# AVOID: redundant prefixes when directory provides context
src/configuration/config_loader           # redundant "config_"
src/user_management/user_profile           # redundant "user_"
src/payment_processing/payment_stripe      # redundant "payment_"

# PREFER: let directory provide context
src/configuration/loader                   # clear and concise
src/user_management/profile                # directory provides context
src/payment_processing/stripe_integration  # specific without redundancy
```

## Organizational Benefits

**Good naming structure provides:**

- **Immediate code navigation** - developers know where to find functionality
- **Clear ownership** - each directory has a specific purpose and maintainer
- **Reduced merge conflicts** - related changes are grouped together
- **Easier onboarding** - new developers can understand organization quickly
- **Natural API boundaries** - directory structure reflects system architecture

**Warning Signs (Directory Needs Refactoring):**

- Directory contains unrelated modules (mixed concerns)
- Directory name doesn't describe most of its contents
- You can't explain the directory purpose in one sentence
- New developers ask "where should this code go?"
- Multiple teams modify the same directory for unrelated features
