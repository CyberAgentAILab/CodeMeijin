<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H6: Artificial Parameter Grouping

**Severity:** HIGH — Fix before merging.

**Trigger:** A function's declared dependency is larger than what it uses: an options object groups unrelated parameters, or the function reads only a few fields of a large object it receives.

**How to fix:** Pass each parameter explicitly, or pass only the fields the function reads. See [T6: Config Object Decomposition](../transformations/T6.md) or [T13: Partial Object Usage Fix](../transformations/T13.md).

Two related patterns share this root cause:

1. Parameters bundled into a config/options object used across multiple unrelated call sites — not because they share meaning, but to reduce argument count.
2. A function accepts a large object but reads only a few of its fields; the rest are irrelevant to that function's operation.

Variant 1 takes T6: remove the config object and pass each parameter to the function that needs it. Variant 2 takes T13: replace the object parameter with the fields the function uses. See [Python Code Structure](../python/coding/code_structure.md#constant-configuration-vs-artificial-grouping) for the distinction between shared constants and artificial grouping, and [Data Shapes](../principles/data_shapes.md) for why the dict form of Variant 2b (literal-key reads) signals a schema mis-modeled as a mapping.

```python
# Variant 1: config object spread across unrelated consumers
from dataclasses import dataclass

@dataclass
class ProcessingConfig:  # ← used by 5 different, unrelated functions — VIOLATION
    delimiter: str
    encoding: str
    skip_rows: int
    max_rows: int

def read_file(path, config: ProcessingConfig): ...
def write_file(path, config: ProcessingConfig): ...
def validate_rows(config: ProcessingConfig): ...
```

<!-- pytest-codeblocks:cont -->
```python
class Mailer:
    def send(self, address: str, subject: str) -> None: ...

mailer = Mailer()

# Variant 2a: function reads only one field of a large object
@dataclass
class UserProfile:
    user_id: str
    email: str
    display_name: str
    avatar_url: str
    preferences: dict

def send_welcome_email(profile: UserProfile):
    mailer.send(profile.email, "Welcome!")  # ← only email used — VIOLATION

# Variant 2b: same smell with a plain dict
def send_welcome_email_from_dict(user: dict):
    mailer.send(user["email"], "Welcome!")  # ← only "email" key used — VIOLATION
```

**Why it's harmful:**

- **Signature lies about dependencies:** `send_welcome_email` declares it needs a `UserProfile` but actually needs only `profile.email`. Callers cannot tell what the function truly depends on without reading the implementation.
- **Forced construction cost:** Callers must build or supply the entire object even when they only want to invoke a narrow operation. A test for `send_welcome_email` must populate `user_id`, `display_name`, `avatar_url`, and `preferences` even though none of them are used.
- **Change amplification:** Adding a new field to `ProcessingConfig` or `UserProfile` for one consumer silently requires updates to every other consumer's construction, test setup, and type-checks — even those that never read the new field.
- **Wide blast radius for refactoring:** `ProcessingConfig` becomes a system-wide dependency. Modifying one function's needs forces changes across every unrelated consumer's type signatures.
