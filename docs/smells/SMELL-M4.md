<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-M4: Magic Values

**Severity:** MEDIUM — Fix when touching the file.

**Trigger:** A literal value appears in code where a name would tell the reader what it means.

**How to fix:** Extract the value into a named constant, or into an enumeration when it is one of a fixed set of choices. See [T11: Magic Value Extraction](../transformations/T11.md).

An Enum makes a string typo-safe and lets a checker confirm every case is handled. A named constant for a number lives at module level.

```python
import time

def calculate_expiration(user):
    if user['status'] == 'active':      # ← VIOLATION: what other statuses exist?
        return time.time() + 86400      # ← VIOLATION: what does 86400 represent?


now = time.time()
assert calculate_expiration({'status': 'active'}) > now + 86400 - 1
assert calculate_expiration({'status': 'inactive'}) is None
```

```typescript
// verify-skip: pseudo-code illustration; { ... } is not valid TypeScript syntax
if (user.status === 4) { ... }           // VIOLATION: what is 4?
if (config.mode === 'legacy_v2') { ... } // VIOLATION: typo-prone silent failure
```

**Where the meaning comes from.** Every literal means something. Neither the value nor the position of the literal decides the verdict. The question is where its meaning comes from:

- **The line itself gives the meaning.** Arithmetic or the language's own syntax: `count = 0`, `index + 1`, `total / 2`, `items[-1]`. The literal needs no name.
- **A decision made elsewhere gives the meaning.** The project, a library or a protocol decided it: a status, a flag, a limit, a duration, the `-1` that `str.find()` returns for "not found", or the HTTP status `404`. The literal copies only the value, and the reader at the line cannot see the decision. The literal needs a name, such as `NOT_FOUND = -1` or `HTTPStatus.NOT_FOUND`.

This code shows the boundary:

```python
import time

SECONDS_PER_DAY = 86400                # OK: this assignment is the name


def is_legacy_mode(mode):
    return mode == 'legacy_v2'         # VIOLATION: a typo fails silently


def calculate_expiration():
    return time.time() + 86400         # VIOLATION: what is 86400?


def require_path(path):
    if not path:
        raise ValueError("path is empty")  # OK: the message explains itself
    return path


def add(left, right):
    return left + right


assert add(2, 3) == 5                  # OK: test values are the specification
assert is_legacy_mode('legacy_v2')
assert require_path('notes.txt') == 'notes.txt'
now = time.time()
# -1s tolerance: time.time() can step back (NTP)
assert calculate_expiration() >= now + SECONDS_PER_DAY - 1
```

The same value can fall on either side. `-1` as an index gets its meaning from the language's syntax, but the `-1` that `str.find()` returns, or that a project's own flag returns, was decided elsewhere.

```python
NOT_FOUND = -1          # OK: this assignment names str.find()'s decision
PORT_SEPARATOR = ':'    # OK: this assignment names the protocol's decision


def last_item(items):
    return items[-1]     # OK: the language's syntax defines index -1


def has_port(address):
    return address.find(PORT_SEPARATOR) != NOT_FOUND


def validate_username(name):
    if not name.isalnum():
        return -1        # VIOLATION: only the callers tell what -1 means
    return 0             # VIOLATION: only the callers tell what 0 means


assert last_item([1, 2, 3]) == 3
assert has_port('localhost:8080')
assert not has_port('localhost')
assert validate_username('ann!') == -1
assert validate_username('ann') == 0
```

**Why it's harmful:** A literal copies a decision without its name. The reader cannot see the decision where the value is used, and must read callers or definitions to find it. Each copy is a separate record of the same decision, so when the decision changes, every copy must be found and updated by hand. A string copy can also contain a typo that no compile-time check catches. A named constant or an enumeration records the decision once and shows it wherever the value is used.
