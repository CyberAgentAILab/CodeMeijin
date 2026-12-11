# Testing Guidelines

This document covers Python-specific testing practices (pytest) and quality standards. The language-agnostic principles live in [Testing Principles](../../principles/testing.md); this page adds concrete pytest examples and configuration.

## Testing Objectives

See [Testing Objectives](../../principles/testing.md#testing-objectives) for why we test.

## Testing Strategy for Small Functions

See [Testing Strategy for Small Functions](../../principles/testing.md#testing-strategy-for-small-functions) for the tiered approach, the "Is it a public API?" decision tree, and the rationale.

The examples below show the strategy applied in Python.

### Tier 1: Public APIs (MUST Test Directly)

<!-- not executed: depends on the bcrypt-backed hashing shown below -->
<!-- pytest.mark.skip -->
```python
# Public API - MUST test directly
def register_user(email: str, password: str) -> dict:
    """Main entry point for user registration."""
    validated_email = _validate_email_format(email)
    hashed_password = _hash_password(password)
    return _save_user_to_database(validated_email, hashed_password)
```

### Tier 2: Private Helpers (Pragmatic Approach)

```python
# Private helper - test indirectly through register_user
def _validate_email_format(email: str) -> str:
    """Simple formatting - covered by public API test."""
    return email.lower().strip()

# Minimal public entry point; the private helper is covered *through* it rather
# than tested directly, exactly as this tier recommends.
def register_user(email: str) -> dict:
    return {"email": _validate_email_format(email)}

assert register_user("  Alice@Example.COM  ") == {"email": "alice@example.com"}
```

<!-- not executed: requires the bcrypt library -->
<!-- pytest.mark.skip -->
```python
# Private helper - test DIRECTLY (critical security logic!)
def _hash_password(password: str) -> bytes:
    """Password hashing is security-critical - needs direct tests."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())
```

### Tier 3: Use Coverage to Verify

<!-- not executed: shell commands -->
<!-- pytest.mark.skip -->
```bash
# Run tests with coverage
pytest --cov=src --cov-report=term-missing

# Generate detailed HTML report
pytest --cov=src --cov-report=html
```

### Example: Complete Module Testing

<!-- not executed: requires the bcrypt library -->
<!-- pytest.mark.skip -->
```python
# module: user_service.py

def register_user(email: str, password: str) -> dict:
    """Public API - test directly."""
    validated_email = _validate_and_normalize_email(email)
    hashed_password = _hash_password_securely(password)
    user_id = _generate_user_id()
    return _save_user(user_id, validated_email, hashed_password)

def _validate_and_normalize_email(email: str) -> str:
    """Private - has edge cases, test directly."""
    email = email.lower().strip()
    if "@" not in email or "." not in email.split("@")[1]:
        raise ValueError("Invalid email format")
    return email

def _hash_password_securely(password: str) -> bytes:
    """Private - critical security, test directly."""
    if len(password) < 8:
        raise ValueError("Password too short")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

def _generate_user_id() -> str:
    """Private - simple, test indirectly."""
    return str(uuid.uuid4())

def _save_user(user_id: str, email: str, password: bytes) -> dict:
    """Private - simple, test indirectly."""
    return {"id": user_id, "email": email}
```

<!-- not executed: requires the bcrypt library -->
<!-- pytest.mark.skip -->
```python
# test_user_service.py

class TestRegisterUser:
    """Test public API - Tier 1."""

    def test_register_user_with_valid_inputs(self):
        """Test successful registration."""
        result = register_user("test@example.com", "password123")
        assert result["email"] == "test@example.com"
        assert "id" in result

class TestValidateAndNormalizeEmail:
    """Test private helper directly - has edge cases (Tier 2)."""

    def test_normalizes_email_to_lowercase(self):
        """Test email normalization."""
        result = _validate_and_normalize_email("TEST@EXAMPLE.COM")
        assert result == "test@example.com"

    def test_rejects_invalid_email_format(self):
        """Test email validation."""
        with pytest.raises(ValueError):
            _validate_and_normalize_email("notanemail")

class TestHashPasswordSecurely:
    """Test private helper directly - critical security (Tier 2)."""

    def test_rejects_short_passwords(self):
        """Test password length validation."""
        with pytest.raises(ValueError):
            _hash_password_securely("short")

    def test_returns_bcrypt_hash(self):
        """Test password hashing."""
        result = _hash_password_securely("password123")
        assert isinstance(result, bytes)

# _generate_user_id and _save_user tested indirectly through register_user
```

## What to Test

See [What to Test](../../principles/testing.md#what-to-test) for the categories (happy path, edge cases, error cases).

**1. Happy Path (Normal Cases)**
```python
def test_calculate_discount_with_valid_inputs():
    """Test discount calculation with normal inputs."""
    result = calculate_discount(price=100, discount_percent=20)
    assert result == 80

def test_format_user_name_with_valid_inputs():
    """Test user name formatting with normal inputs."""
    result = format_user_name("john", "doe")
    assert result == "John Doe"

def calculate_discount(price, discount_percent):
    return price * (1 - discount_percent / 100)

def format_user_name(first, last):
    return f"{first.capitalize()} {last.capitalize()}"[:100]

test_calculate_discount_with_valid_inputs()
test_format_user_name_with_valid_inputs()
```

**2. Edge Cases (Boundary Conditions)**
```python
def test_calculate_discount_with_zero_discount():
    """Test discount calculation with zero percent discount."""
    result = calculate_discount(price=100, discount_percent=0)
    assert result == 100

def test_calculate_discount_with_hundred_percent():
    """Test discount calculation with maximum discount."""
    result = calculate_discount(price=100, discount_percent=100)
    assert result == 0

def test_format_user_name_with_very_long_names():
    """Test name formatting with maximum length names."""
    long_name = "a" * 50
    result = format_user_name(long_name, long_name)
    assert len(result) <= 100

def calculate_discount(price, discount_percent):
    return price * (1 - discount_percent / 100)

def format_user_name(first, last):
    return f"{first.capitalize()} {last.capitalize()}"[:100]

test_calculate_discount_with_zero_discount()
test_calculate_discount_with_hundred_percent()
test_format_user_name_with_very_long_names()
```

**3. Error Cases (Invalid Inputs)**
```python
def test_calculate_discount_rejects_none_price():
    """Test that None price raises appropriate error."""
    with pytest.raises(TypeError):
        calculate_discount(None, 20)

def test_calculate_discount_rejects_negative_discount():
    """Test that negative discount raises ValueError."""
    with pytest.raises(ValueError):
        calculate_discount(100, -10)

import pytest

def calculate_discount(price, discount_percent):
    if price is None:
        raise TypeError("price must not be None")
    if discount_percent < 0:
        raise ValueError("discount_percent must not be negative")
    return price * (1 - discount_percent / 100)

test_calculate_discount_rejects_none_price()
test_calculate_discount_rejects_negative_discount()
```

## Test Structure (AAA Pattern)

See [Test Structure (AAA Pattern)](../../principles/testing.md#test-structure-aaa-pattern) for the Arrange-Act-Assert principle and its benefits.

```python
def test_calculate_total_price():
    """Test total price calculation with tax."""
    # Arrange - Set up test data
    base_price = 100
    tax_rate = 0.1

    # Act - Execute the function being tested
    total = calculate_total_price(base_price, tax_rate)

    # Assert - Verify the result
    assert total == 110

def calculate_total_price(base, tax_rate):
    return round(base * (1 + tax_rate), 2)

test_calculate_total_price()
```

## Test Naming Conventions

See [Test Naming Conventions](../../principles/testing.md#test-naming-conventions) for the `test_<function>_<scenario>_<expected>` format and rationale.

**Examples:**

```python
# Good: Descriptive, explains what and why
def test_calculate_discount_with_valid_inputs_returns_correct_amount():
    pass

def test_validate_email_with_invalid_format_raises_value_error():
    pass

def test_save_user_profile_with_nonexistent_directory_creates_directory():
    pass

# Avoid: Vague or unclear
def test_format():  # Bad: What does it format? What's being tested?
    pass

def test_user():  # Bad: Too generic
    pass
```

### Docstring Requirements

Every test MUST have a docstring explaining what is being tested:

```python
def test_calculate_discount_with_none_price_returns_none():
    """Test that None price values are handled by returning None."""
    result = calculate_discount(None, 20)
    assert result is None

def calculate_discount(price, discount_percent):
    if price is None:
        return None
    return price * (1 - discount_percent / 100)

test_calculate_discount_with_none_price_returns_none()
```

## Test Isolation and Independence

See [Test Isolation and Independence](../../principles/testing.md#test-isolation-and-independence) for the rule that tests must not share state or depend on order.

### Avoid This (Tests With Dependencies)

```python
# Bad: Tests depend on execution order
shared_data: list[str] = []

def test_add_item():
    """Add item to shared list."""
    shared_data.append("item")
    assert len(shared_data) == 1

def test_list_has_item():
    """Check if shared list has item."""
    # This test fails if test_add_item doesn't run first!
    assert "item" in shared_data

test_add_item()
test_list_has_item()
```

### Prefer This (Independent Tests)

```python
# Good: Each test is self-contained
def test_add_item_to_empty_list():
    """Test adding item to a new list."""
    data = []
    data.append("item")
    assert len(data) == 1

def test_list_contains_added_item():
    """Test that list contains item after adding."""
    data = ["item"]
    assert "item" in data

test_add_item_to_empty_list()
test_list_contains_added_item()
```

## Mocking External Dependencies

See [Mocking External Dependencies](../../principles/testing.md#mocking-external-dependencies) for why external calls must be mocked.

### Example: Mocking Database Connection

```python
import pytest
from unittest.mock import Mock, patch

def test_fetch_users_returns_user_list():
    """Test fetching users returns expected format."""
    # Arrange - Create mock connection and cursor
    mock_connection = Mock()
    mock_cursor = Mock()
    mock_connection.cursor.return_value = mock_cursor

    expected_users = [
        (1, "alice@example.com", "Alice"),
        (2, "bob@example.com", "Bob")
    ]
    mock_cursor.fetchall.return_value = expected_users

    # Act
    users = fetch_users(mock_connection)

    # Assert
    assert users == expected_users
    mock_cursor.execute.assert_called_once()
    mock_cursor.close.assert_called_once()

def fetch_users(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, name FROM users")
    rows = cursor.fetchall()
    cursor.close()
    return rows

test_fetch_users_returns_user_list()
```

### Example: Mocking File System Operations

<!-- not executed: patches an undefined file_manager module -->
<!-- pytest.mark.skip -->
```python
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from file_manager import save_user_report

def test_save_user_report_creates_directory():
    """Test that save creates output directory if it doesn't exist."""
    # Arrange
    mock_report = Mock()
    mock_path = MagicMock(spec=Path)

    # Act
    with patch('file_manager.Path', return_value=mock_path):
        save_user_report(mock_report, Path("output"), "report.pdf")

    # Assert
    mock_path.mkdir.assert_called_once_with(parents=True, exist_ok=True)
```

## Pytest Configuration and Best Practices

### Required Dependencies

Add to `pyproject.toml`:

```toml
[project.optional-dependencies]
test = [
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.11.0",
]
```

### Project Structure

```
project/
├── src/
│   ├── user_service.py
│   ├── payment_processor.py
│   └── ...
├── tests/
│   ├── test_user_service.py
│   ├── test_payment_processor.py
│   └── ...
├── pyproject.toml
└── pytest.ini
```

### pytest.ini Configuration

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    --strict-markers
    --cov=src
    --cov-report=term-missing
    --cov-report=html
    --cov-fail-under=80
    --doctest-modules
```

## Coverage Requirements

See [Coverage Requirements](../../principles/testing.md#coverage-requirements) for what coverage must reach. Set the minimum in the coverage tool's configuration, as below.

### Measuring Coverage

<!-- not executed: shell commands -->
<!-- pytest.mark.skip -->
```bash
# Run tests with coverage report
pytest --cov=src --cov-report=term-missing

# Generate HTML coverage report
pytest --cov=src --cov-report=html
```

Set the minimum in your project's `pyproject.toml`, so every run that measures coverage fails
below it:

```toml
[tool.coverage.report]
fail_under = 80
```

## Fixtures for Test Setup

See [Fixtures for Test Setup](../../principles/testing.md#fixtures-for-test-setup) for the purpose of fixtures. Use pytest fixtures for common setup code:

```python
import pytest
from pathlib import Path
import tempfile

@pytest.fixture
def temp_output_directory():
    """Create temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)

@pytest.fixture
def sample_user_data():
    """Provide sample user data for tests."""
    return [
        {"id": 1, "name": "Alice", "email": "alice@example.com"},
        {"id": 2, "name": "Bob", "email": "bob@example.com"},
        {"id": 3, "name": "Charlie", "email": "charlie@example.com"}
    ]

def test_export_users_creates_files(
    sample_user_data,
    temp_output_directory
):
    """Test user export creates expected files."""
    export_users_to_csv(
        sample_user_data,
        str(temp_output_directory)
    )

    generated_files = list(temp_output_directory.glob("*.csv"))
    assert len(generated_files) == 1

import csv

def export_users_to_csv(users, output_dir):
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    target_file = output_path / "users.csv"
    with target_file.open("w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["id", "name", "email"])
        writer.writeheader()
        writer.writerows(users)

example_users = [
    {"id": 1, "name": "Alice", "email": "alice@example.com"},
    {"id": 2, "name": "Bob", "email": "bob@example.com"},
]
with tempfile.TemporaryDirectory() as output_directory:
    test_export_users_creates_files(example_users, Path(output_directory))
```

## Parametrized Tests

See [Parametrized Tests](../../principles/testing.md#parametrized-tests) for the concept. Use pytest parametrization to test multiple inputs efficiently:

```python
import pytest

@pytest.mark.parametrize("price,discount,expected", [
    (100, 10, 90),
    (200, 25, 150),
    (50, 50, 25),
])
def test_calculate_discount_with_various_inputs(price, discount, expected):
    """Test discount calculation with multiple input combinations."""
    result = calculate_discount(price, discount)
    assert result == expected

def calculate_discount(price, discount_percent):
    return round(price * (1 - discount_percent / 100), 2)

parametrized_cases = [
    (100, 10, 90),
    (200, 25, 150),
    (50, 50, 25),
]
for case_price, case_discount, case_expected in parametrized_cases:
    test_calculate_discount_with_various_inputs(case_price, case_discount, case_expected)
```

## Test Organization

See [Test Organization](../../principles/testing.md#test-organization) for the one-file-per-source-file and grouping conventions.

### One Test File Per Source File

```
src/user_service.py → tests/test_user_service.py
src/payment_processor.py → tests/test_payment_processor.py
```

### Group Related Tests in Classes

```python
class TestUserValidation:
    """Tests for user data validation functions."""

    def test_validate_with_valid_inputs(self):
        """Test validation with normal inputs."""
        pass

    def test_validate_with_edge_cases(self):
        """Test validation with edge case inputs."""
        pass

class TestEmailFormatting:
    """Tests for email formatting functions."""

    def test_format_normalizes_case(self):
        """Test email formatting normalizes to lowercase."""
        pass
```

## Running Tests

<!-- not executed: shell commands -->
<!-- pytest.mark.skip -->
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_user_service.py

# Run specific test
pytest tests/test_user_service.py::test_validate_email

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=src --cov-report=term-missing

# Run only failed tests from last run
pytest --lf

# Run tests in parallel (requires pytest-xdist)
pytest -n auto
```

## Common Testing Anti-Patterns to Avoid

See [Common Testing Anti-Patterns to Avoid](../../principles/testing.md#common-testing-anti-patterns-to-avoid) for the full list. Python examples:

### ❌ Testing Implementation Details

```python
# Bad: Tests internal implementation
def test_calculate_uses_multiplication():
    """Test that calculate_discount uses multiplication."""
    source = inspect.getsource(calculate_discount)
    assert "*" in source  # Fragile! Implementation detail

import inspect
import importlib.util
import tempfile
from pathlib import Path

function_source = (
    "def calculate_discount(price, discount_percent):\n"
    "    return price * (1 - discount_percent / 100)\n"
)
with tempfile.TemporaryDirectory() as module_directory:
    module_path = Path(module_directory) / "discount_module.py"
    module_path.write_text(function_source)
    spec = importlib.util.spec_from_file_location("discount_module", module_path)
    assert spec is not None and spec.loader is not None
    discount_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(discount_module)
    calculate_discount = discount_module.calculate_discount
    test_calculate_uses_multiplication()
```

### ❌ Multiple Assertions Testing Different Things

```python
# Bad: Multiple unrelated assertions
def test_everything():
    """Test all functionality at once."""
    result1 = calculate_discount(100, 20)
    result2 = format_user_name("john", "doe")
    email = validate_email("test@example.com")
    assert result1 == 80
    assert result2 == "John Doe"
    assert email is not None

def calculate_discount(price, discount_percent):
    return price * (1 - discount_percent / 100)

def format_user_name(first, last):
    return f"{first.capitalize()} {last.capitalize()}"

def validate_email(email):
    return email.strip().lower()

test_everything()
```

### ❌ Tests That Depend on External State

<!-- not executed: reads a fixed external path by design -->
<!-- pytest.mark.skip -->
```python
# Bad: Depends on file system state
def test_reads_config():
    """Test reading config file."""
    # Assumes config.json exists in specific location
    config = load_config("/etc/myapp/config.json")
    assert config["api_key"] is not None
```
