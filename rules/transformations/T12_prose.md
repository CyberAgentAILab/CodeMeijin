**Problem:** The function is an artificial fan-out wrapper. Its argument list grows in lockstep with call-site needs rather than reflecting a meaningful abstraction. The operation itself is buried and cannot be reused on a single item without calling the full N-argument wrapper.

**Solution:** Extract the common operation as a single-argument utility function. Call it N times from the orchestrator. For a truly uniform operation (identical call per argument), a generator expression or list comprehension may replace the wrapper entirely.

**Guideline:** [Python Function Design](../python/coding/function_design.md#function-arguments-limits)

## Python

```python
from pathlib import Path

# BEFORE: 4-argument wrapper — each path normalized independently
def normalize_project_paths(
    source_dir: str,
    output_dir: str,
    log_dir: str,
    cache_dir: str,
) -> tuple[Path, Path, Path, Path]:
    return (
        Path(source_dir).expanduser().resolve(),
        Path(output_dir).expanduser().resolve(),
        Path(log_dir).expanduser().resolve(),
        Path(cache_dir).expanduser().resolve(),
    )


source_dir, output_dir, log_dir, cache_dir = normalize_project_paths(
    "~/projects/myapp/src",
    "~/projects/myapp/build",
    "~/projects/myapp/logs",
    "~/projects/myapp/.cache",
)
assert isinstance(source_dir, Path)
assert source_dir.is_absolute()
assert "~" not in str(cache_dir)  # expanduser() resolved the home marker
```

```python
from pathlib import Path

# AFTER: single-argument utility — independently testable and reusable
def normalize_path(raw: str) -> Path:
    return Path(raw).expanduser().resolve()

# The wrapper function is gone. The caller applies the utility directly:
raw_source_dir = "~/projects/myapp/src"
raw_output_dir = "~/projects/myapp/build"
raw_log_dir    = "~/projects/myapp/logs"
raw_cache_dir  = "~/projects/myapp/.cache"
source_dir = normalize_path(raw_source_dir)
output_dir = normalize_path(raw_output_dir)
log_dir    = normalize_path(raw_log_dir)
cache_dir  = normalize_path(raw_cache_dir)

assert isinstance(source_dir, Path)
assert source_dir.is_absolute()
assert "~" not in str(cache_dir)  # expanduser() resolved the home marker
```

When the operation is completely uniform across all items, a generator expression replaces the wrapper:

<!-- pytest-codeblocks:cont -->
```python
# For a homogeneous collection, inline with a generator — no wrapper needed
raw_paths = ["~/projects/myapp/src", "~/projects/myapp/build"]
paths = tuple(normalize_path(p) for p in raw_paths)

assert len(paths) == 2
assert all(single_path.is_absolute() for single_path in paths)
```

## TypeScript

```typescript
// BEFORE: 4-argument wrapper — same transform applied to each independently
function formatUserFields(
    firstName: string,
    lastName: string,
    email: string,
    phone: string,
): string[] {
    return [
        firstName.trim().toLowerCase(),
        lastName.trim().toLowerCase(),
        email.trim().toLowerCase(),
        phone.trim().toLowerCase(),
    ];
}
```

```typescript
// AFTER: single-argument utility — reusable wherever normalisation is needed
function normalizeTextField(value: string): string {
    return value.trim().toLowerCase();
}

// The wrapper function is gone. The caller applies the utility directly:
const firstName = "  Alice ";
const lastName  = "  Smith ";
const email     = "  ALICE@EXAMPLE.COM  ";
const phone     = "  +1-555-0100  ";
const normalizedFirstName = normalizeTextField(firstName);
const normalizedLastName  = normalizeTextField(lastName);
const normalizedEmail     = normalizeTextField(email);
const normalizedPhone     = normalizeTextField(phone);
```
