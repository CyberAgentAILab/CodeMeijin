# Docstring Guidelines

This document covers when and how to write docstrings, including code examples that double as executable doctests.

## When to Write Docstrings

**Required:**

- All public functions, classes, and public methods
- Any function whose behavior is not fully conveyed by its name and type signature

**Optional:**

- Private helpers where the name fully conveys intent (e.g., `_normalize_to_lowercase`)

**Not needed:**

- Single-line lambdas
- Trivially named one-liners where a docstring would only restate the name

## Google Style Format

Use Google style for all docstrings. The structure is:

<!-- not executed: docstring example references undefined types -->
<!-- pytest.mark.skip -->
```python
def fetch_user(user_id: int) -> User:
    """Fetch a user record by its ID.

    Args:
        user_id: The unique identifier of the user.

    Returns:
        The User object matching the given ID.

    Raises:
        UserNotFoundError: If no user exists with that ID.

    Example:
        >>> fetch_user(42)
        User(id=42, name='Alice')
    """
```

### Rules

- **First line**: imperative one-liner summary
- **Blank line** before sections when an extended description or sections follow
- **`Args:`** — one entry per parameter; omit entirely if the function takes no parameters
- **`Returns:`** — describe the return value; omit for functions that return `None`
- **`Raises:`** — list only exceptions the caller is expected to handle
- **`Example:`** (singular) for one snippet; **`Examples:`** for multiple; omit if no illustrative example is needed
- Do not restate type annotations in `Args:` — the signature already has them

### Minimal example (no sections needed)

```python
def reverse_string(text: str) -> str:
    """Return the characters of text in reverse order."""
    return text[::-1]


assert reverse_string("abc") == "cba"
assert reverse_string("") == ""
```

## Code Examples in Docstrings

The `Example:` section illustrates typical usage. Keep it minimal:

- Show the single most common happy-path call
- Make it copy-pasteable with no extra setup
- Do not replicate edge cases or error paths already covered by pytest

```python
def calculate_discount(price: float, discount_percent: float) -> float:
    """Return the price after applying a percentage discount.

    Args:
        price: The original price.
        discount_percent: The discount to apply, as a percentage (0–100).

    Returns:
        The discounted price.

    Example:
        >>> calculate_discount(100, 20)
        80.0
    """
    return price * (1 - discount_percent / 100)


assert calculate_discount(100, 20) == 80.0
assert calculate_discount(50, 0) == 50.0
```

## Doctests

The `>>>` lines in `Example:` / `Examples:` sections are valid doctests and run
automatically as part of the standard pytest suite. The `--doctest-modules` flag
is already included in the recommended `pytest.ini` configuration in
[Testing Guidelines](testing.md#pytest-configuration-and-best-practices).

To run doctests in isolation:

<!-- not executed: shell commands -->
<!-- pytest.mark.skip -->
```bash
python -m pytest --doctest-modules src/
```

### Division of responsibility

| Concern | Where to cover it |
|---|---|
| Typical usage example | doctest in `Example:` section |
| Edge cases and boundary values | pytest |
| Exception / error paths | pytest |
| Complex setup or mocking | pytest |

### Doctest constraints

- The **call under test** should fit in **1–2 lines**; move it to pytest if it needs more
- Inline helper definitions (e.g. a small callback or producer function) are allowed when unavoidable — keep them as short as possible
- Doctests must be **deterministic** — no random values, no timestamps, no object addresses
- Do not test side effects (file writes, network calls, database writes) in doctests

```python
# Bad: output includes a memory address — non-deterministic
# >>> MyClass()
# <MyClass object at 0x...>

# Good: repr is deterministic
# >>> calculate_discount(50, 10)
# 45.0
```

When the function takes a callable, define a minimal inline helper before the call:

<!-- not executed: docstring-only illustration -->
<!-- pytest.mark.skip -->
```python
def iter_from_thread(producer_fn, buffer_size=2, join_timeout=5.0):
    """Yield items produced by producer_fn running in a background thread.

    ...

    Example:
        >>> import queue
        >>> def producer(q):
        ...     q.put("hello")
        ...     q.put(None)
        >>> list(iter_from_thread(producer))
        ['hello']
    """
```

## Anti-patterns to Avoid

### Restating the type annotation

<!-- not executed: docstring-only illustration -->
<!-- pytest.mark.skip -->
```python
# Bad: type is already in the signature
def add_numbers(first_number: int, second_number: int) -> int:
    """Add two numbers.

    Args:
        first_number (int): The first number.
        second_number (int): The second number.
    """

# Good: omit the type; describe meaning when it adds value
def add_numbers(first_number: int, second_number: int) -> int:
    """Return the sum of two integers."""
```

### Docstring that just repeats the function name

<!-- not executed: docstring-only illustration -->
<!-- pytest.mark.skip -->
```python
# Bad: adds no information
def calculate_discount(price: float, discount_percent: float) -> float:
    """Calculate discount."""

# Good: says what is returned and how
def calculate_discount(price: float, discount_percent: float) -> float:
    """Return the price after applying a percentage discount."""
```

### Doctest with side effects

<!-- not executed: docstring-only illustration -->
<!-- pytest.mark.skip -->
```python
# Bad: side effect in doctest makes it environment-dependent
def save_report(report: dict, output_path: str) -> None:
    """Save a report to disk.

    Example:
        >>> save_report({"title": "Q1"}, "/tmp/report.json")  # writes a file
    """

# Good: leave side-effect functions to pytest with mocking
def save_report(report: dict, output_path: str) -> None:
    """Save a report as JSON to the given path.

    Args:
        report: The report data to serialize.
        output_path: Filesystem path for the output file.
    """
```
