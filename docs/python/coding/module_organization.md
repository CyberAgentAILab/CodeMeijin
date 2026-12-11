# Module Organization Guidelines

This document covers best practices for organizing code into modules, managing dependencies, and creating maintainable project structures.

## Avoid Hardcoding Environment-Dependent Values

The rule, rationale, and benefits are language-agnostic: see [Avoid Hardcoding Environment-Dependent Values](../../principles/module_organization.md#avoid-hardcoding-environment-dependent-values). Python-specific examples follow.

**Avoid this (hardcoded environment-dependent values):**
<!-- not executed: requires the requests library -->
<!-- pytest.mark.skip -->
```python
def load_data():
    # Bad: Hardcoded absolute path specific to one machine
    with open('/Users/john/Documents/data.csv', 'r') as f:
        return f.read()

def connect_to_api():
    # Bad: Hardcoded URL and credentials
    api_url = "http://localhost:3000/api"
    api_key = "abc123secretkey"
    return requests.get(f"{api_url}/data", headers={"Authorization": api_key})

def save_results(data):
    # Bad: Hardcoded Windows-specific path
    output_path = "C:\\Users\\john\\results\\output.txt"
    with open(output_path, 'w') as f:
        f.write(data)
```

**Prefer this (configurable environment values):**
<!-- not executed: requires the requests library -->
<!-- pytest.mark.skip -->
```python
def load_data(file_path):
    # Good: File path passed as parameter
    with open(file_path, 'r') as f:
        return f.read()

def connect_to_api(api_url, api_key):
    # Good: Configuration passed as parameters
    return requests.get(f"{api_url}/data", headers={"Authorization": api_key})

def save_results(data, output_directory):
    # Good: Output directory configurable
    output_path = Path(output_directory) / "output.txt"
    with open(output_path, 'w') as f:
        f.write(data)

# Usage with configuration
config = {
    "data_file": "data/input.csv",
    "api_url": os.environ["API_URL"],
    "api_key": os.environ["API_KEY"],
    "output_dir": "results"
}

data = load_data(config["data_file"])
api_response = connect_to_api(config["api_url"], config["api_key"])
save_results(data, config["output_dir"])
```

**Better alternatives for environment-dependent values:**

1. **Configuration files:**
<!-- not executed: requires PyYAML / Hydra -->
<!-- pytest.mark.skip -->
```python
# config.yaml
data_file: "data/input.csv"
api_url: "https://api.example.com"
output_directory: "results"

# Code
def load_config(config_path):
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)
```

2. **Environment variables:**
```python
import os
from unittest.mock import patch

def get_database_url():
    return os.environ["DATABASE_URL"]

def get_api_endpoint():
    return os.environ["API_ENDPOINT"]

with patch.dict(os.environ, {
    "DATABASE_URL": "postgres://localhost:5432/app",
    "API_ENDPOINT": "https://api.example.com",
}):
    assert get_database_url() == "postgres://localhost:5432/app"
    assert get_api_endpoint() == "https://api.example.com"
```

3. **Relative paths:**
```python
from pathlib import Path

def get_data_directory():
    # Good: Relative to current working directory
    return Path.cwd() / "data"

def get_config_file():
    # Good: Relative to script location
    return Path(__file__).parent / "config.yaml"

data_directory = get_data_directory()
assert data_directory == Path.cwd() / "data"
assert data_directory.name == "data"
```

## Configuration Validation: Fail-Fast for All Parameters

**FAIL-FAST PHILOSOPHY** - All configuration parameters must be explicitly provided. No hardcoded defaults.

### Core Principle

**Every parameter must come from configuration files or be explicitly specified.** This ensures:

- Full reproducibility of every run and deployment
- Complete visibility of all parameters in configuration files
- No hidden assumptions in code
- Version control tracks all parameter changes

### The Fail-Fast Rule

All configuration must fail-fast when missing:

- ✅ **API endpoints/URLs** - Wrong URL connects to wrong system
- ✅ **Database connection strings** - Wrong DB causes data corruption/isolation breach
- ✅ **Authentication credentials** - Security critical
- ✅ **Store IDs / Tenant IDs** - Wrong ID violates data isolation
- ✅ **Service ports** - Port mismatch causes connection failures
- ✅ **Feature flags** - Affects application behavior
- ✅ **File paths** - Wrong path risks data loss or failures
- ✅ **Request timeouts** - Affects system behavior and user experience
- ✅ **Retry counts** - Affects reliability and performance
- ✅ **Log levels** - Affects debugging and monitoring
- ✅ **Batch sizes** - Affects memory usage and performance

**All parameters must be explicit in configuration files for reproducibility.**

**Implementation: Fail-Fast Pattern**

```python
import os
from unittest.mock import patch

def get_api_url() -> str:
    """Get API URL from environment (required)."""
    return os.environ["API_URL"]

def get_database_url() -> str:
    """Get database URL from environment (required)."""
    return os.environ["DATABASE_URL"]

with patch.dict(os.environ, {
    "API_URL": "https://api.example.com",
    "DATABASE_URL": "postgres://localhost:5432/app",
}):
    assert get_api_url() == "https://api.example.com"
    assert get_database_url() == "postgres://localhost:5432/app"
```


### Why This Matters: The Typo Problem

**Silent failure example:**
```python
import os

# Developer typo: API_ULR instead of API_URL
api_url = os.environ.get("API_ULR", "http://localhost:8000")

# Application silently uses localhost instead of production server
# Causes confusing bugs that are hard to debug

assert api_url == "http://localhost:8000"
```

**Fail-fast solution:**
<!-- not executed: intentionally raises KeyError to show fail-fast -->
<!-- pytest.mark.skip -->
```python
api_url = os.environ["API_ULR"]  # KeyError: 'API_ULR' — caught immediately
```

### Summary: The Core Rule

**"All configuration must fail-fast when missing"**

- All parameters must be explicitly provided in configuration
- No hardcoded defaults (except mathematical/physical constants, universal standards, and conventional API defaults)
- Code fails immediately with clear error messages when parameters are missing

This prevents silent failures from typos, ensures full reproducibility, and makes all parameters visible in configuration files.

## Parameter/Code Separation

**STRICT SEPARATION PRINCIPLE** - Separate code from its parameters for reproducibility and transparency.

### Core Rule

**Functions MUST NOT have default parameter values by default.** All parameters should come from configuration files (YAML, JSON, etc.) or be explicitly provided by the caller.

This rule applies to:

- Application logic parameters
- Algorithm parameters
- System configuration (timeouts, retries, batch sizes)
- File paths and URLs
- Feature flags and thresholds
- Any value that affects program behavior

**Enforcement:**

- Parameters come from configuration files, not hardcoded in functions
- Code fails fast when required parameters are missing from configuration
- Configuration files serve as complete specification of program behavior

### Exceptions (Explicit Allowlist)

Default parameter values are ONLY allowed for:

**1. Mathematical and Physical Constants**

Constants with universally accepted, unchanging values:
```python
import math

def calculate_circle_area(radius, pi=math.pi):
    """OK: Mathematical constant with universal value."""
    return pi * radius ** 2

def calculate_kinetic_energy(mass, velocity):
    """Non-relativistic kinetic energy."""
    return 0.5 * mass * velocity ** 2

assert calculate_circle_area(2) == math.pi * 4
assert calculate_kinetic_energy(mass=2, velocity=3) == 9.0
```

**2. Universal Standards**

Values defined by external standards or specifications:
```python
from http import HTTPStatus

def create_response(data, status_code=HTTPStatus.OK):
    """OK: HTTP status codes are universal standards."""
    return {"data": data, "status": status_code}

response = create_response({"id": 1})
assert response == {"data": {"id": 1}, "status": HTTPStatus.OK}
assert response["status"] == 200
```

**3. Conventional API Defaults**

Defaults that represent the universally expected behavior of a function, where the alternative is an edge case rather than a tuning decision, and where the value does not affect computational results or reproducibility:

```python
def read_file(path, mode="r"):
    """OK: 'r' is the universally expected default for reading."""
    with open(path, mode) as f:
        return f.read()

def parse_csv(path, separator=","):
    """OK: comma is the universally expected CSV separator."""
    ...

def encode_text(text, encoding="utf-8"):
    """OK: UTF-8 is the standard text encoding."""
    ...

import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as temporary_directory:
    sample_file = Path(temporary_directory) / "sample.txt"
    sample_file.write_text("hello world")
    file_contents = read_file(str(sample_file))

assert file_contents == "hello world"
```

The test: **would you ever put this value in a `config.yaml` to tune a run?** If yes, it is a tunable parameter and must come from configuration. If you would only change it for a specific unusual use case, it is a conventional default and may be hardcoded.

**All other parameters MUST come from configuration - no exceptions.**

### Benefits of Parameter/Code Separation

**Reproducibility:**

- Configuration files capture the complete specification of a run
- Easy to reproduce results by reusing configuration
- Version control tracks parameter changes separately from code changes

**Transparency:**

- All parameters visible in one place (config file)
- No need to read code to discover parameter values
- Clear documentation of what parameters exist

**Flexibility:**

- Easy to run the program with different parameters
- No code changes needed to tune parameters
- Configuration can be generated programmatically

**Maintainability:**

- Parameter changes don't require code review
- Reduced risk of introducing bugs when adjusting parameters
- Clear separation of concerns (logic vs. configuration)

**Fail-Fast:**

- Missing parameters caught immediately at startup
- Clear error messages guide users to add missing configuration
- No silent failures from wrong default values

### Tools and Approaches

The core principle is **separation of code and parameters** - the specific tools are flexible.

**Configuration Management Tools:**

Common choices:

- **Hydra** - Compositional configuration framework
- **OmegaConf** - YAML-based configuration with variable interpolation
- **argparse** - Python standard library argument parser
- **configparser** - INI-style configuration files
- **pydantic** - Type-validated configuration with dataclasses

**Choose tools that fit your needs** - the principle (separation) matters more than the specific tool.

### Examples

**❌ Bad: Hardcoded defaults**

<!-- not executed: illustrative; needs fabricated export helpers -->
<!-- pytest.mark.skip -->
```python
def export_orders(orders, batch_size=500, retry_count=3, timeout_seconds=30):
    """BAD: Export parameters hardcoded in function."""
    # Parameters hidden in code
    # Not reproducible - can't see what values were used
    # Must change code to run with different values
    for batch in create_batches(orders, batch_size):
        send_batch(batch, retry_count, timeout_seconds)
```

**✅ Good: Config-based parameters**

<!-- not executed: embeds YAML pseudo-code, not valid Python -->
<!-- pytest.mark.skip -->
```python
# config.yaml
export:
  batch_size: 500
  retry_count: 3
  timeout_seconds: 30

# export.py
def export_orders(orders, config):
    """GOOD: All parameters from configuration."""
    # Validate required parameters
    if "batch_size" not in config:
        raise ValueError("batch_size is required in config")
    if "retry_count" not in config:
        raise ValueError("retry_count is required in config")
    if "timeout_seconds" not in config:
        raise ValueError("timeout_seconds is required in config")

    # Use configuration values
    for batch in create_batches(orders, config["batch_size"]):
        send_batch(batch, config["retry_count"], config["timeout_seconds"])

# Usage
import yaml
with open("config.yaml") as f:
    config = yaml.safe_load(f)

export_orders(orders, config["export"])
```

**✅ Good: Using Hydra (example)**

<!-- not executed: requires PyYAML / Hydra -->
<!-- pytest.mark.skip -->
```python
# config.yaml
export:
  batch_size: 500
  retry_count: 3
  timeout_seconds: 30

# export.py
import hydra
from omegaconf import DictConfig

@hydra.main(config_path=".", config_name="config")
def main(config: DictConfig):
    """Configuration automatically loaded by Hydra."""
    export_orders(orders, config.export)

def export_orders(orders, config):
    """Receives configuration object with all parameters."""
    for batch in create_batches(orders, config.batch_size):
        send_batch(batch, config.retry_count, config.timeout_seconds)
```

**✅ Exception: Mathematical constants**

```python
import math

def calculate_gaussian(x, mean, std, scale, pi=math.pi):
    """OK: pi is a mathematical constant."""
    # scale should come from config if it's a tunable parameter
    # pi=math.pi is OK - it's a universal mathematical constant
    coefficient = scale / (std * math.sqrt(2 * pi))
    exponent = -0.5 * ((x - mean) / std) ** 2
    return coefficient * math.exp(exponent)

peak = calculate_gaussian(x=0.0, mean=0.0, std=1.0, scale=1.0)
assert math.isclose(peak, 1.0 / math.sqrt(2 * math.pi))
```

### Validation Pattern

Always validate that required configuration exists:

<!-- not executed: illustrative; needs fabricated export helpers -->
<!-- pytest.mark.skip -->
```python
def validate_config(config):
    """Validate that all required parameters are present."""
    required_params = ["batch_size", "retry_count", "timeout_seconds"]

    for param in required_params:
        if param not in config:
            raise ValueError(
                f"{param} is required in configuration. "
                f"Add it to your config file."
            )

    return config

# Usage
export_config = validate_config(load_config("config.yaml")["export"])
export_orders(orders, export_config)
```

### Migration Strategy

When updating existing code with hardcoded defaults:

1. **Identify all parameters** - Find functions with default values
2. **Create configuration structure** - Design YAML/JSON schema
3. **Update function signatures** - Remove defaults, add config parameter
4. **Add validation** - Check for required parameters
5. **Update all callers** - Pass configuration objects
6. **Document parameters** - Explain each parameter in config file comments

**Example migration:**

<!-- not executed: embeds YAML pseudo-code, not valid Python -->
<!-- pytest.mark.skip -->
```python
# Before
def process_data(data, threshold=0.5, normalize=True):
    if normalize:
        data = normalize_data(data)
    return filter_by_threshold(data, threshold)

# After
def normalize_scores(data, config):
    # Validate required parameters
    if "threshold" not in config:
        raise ValueError("threshold is required in config")
    if "normalize" not in config:
        raise ValueError("normalize is required in config")

    if config["normalize"]:
        data = normalize_data(data)
    return filter_by_threshold(data, config["threshold"])

# config.yaml
processing:
  threshold: 0.5  # Filtering threshold (0.0 to 1.0)
  normalize: true # Whether to normalize data before filtering

# Usage
config = load_config("config.yaml")
normalize_scores(data, config["processing"])
```

## Avoid Circular Dependencies Between Modules

The rule, rationale, and benefits are language-agnostic: see [Avoid Circular Dependencies Between Modules](../../principles/module_organization.md#avoid-circular-dependencies-between-modules). Python-specific examples follow.

**Avoid this (circular dependencies):**
<!-- not executed: multi-file / cross-module import example -->
<!-- pytest.mark.skip -->
```python
# file: user_manager.py
from order_manager import get_user_orders  # Bad: circular import

def get_user_data(user_id):
    orders = get_user_orders(user_id)
    return {"user_id": user_id, "orders": orders}

# file: order_manager.py
from user_manager import get_user_data  # Bad: circular import

def get_user_orders(user_id):
    user_data = get_user_data(user_id)
    return user_data["orders"]
```

**Prefer this (clear hierarchy with shared utilities):**
<!-- not executed: multi-file / cross-module import example -->
<!-- pytest.mark.skip -->
```python
# file: database_utils.py (base utility - no dependencies)
def fetch_user(user_id):
    return {"user_id": user_id, "name": "John"}

def fetch_orders_for_user(user_id):
    return [{"order_id": "123", "user_id": user_id}]

# file: user_manager.py (application layer - uses utilities)
from database_utils import fetch_user, fetch_orders_for_user

def get_user_with_orders(user_id):
    user = fetch_user(user_id)
    orders = fetch_orders_for_user(user_id)
    return {"user": user, "orders": orders}

# file: order_manager.py (application layer - uses utilities)
from database_utils import fetch_orders_for_user

def get_orders_by_user(user_id):
    return fetch_orders_for_user(user_id)
```

## Extract Uniformly Available Functionality into Separate Modules

The dual-purpose principle, progressive-extraction metrics and thresholds, call-depth limits, and the deep-call-chain anti-pattern are language-agnostic: see [Extract Uniformly Available Functionality into Separate Modules](../../principles/module_organization.md#extract-uniformly-available-functionality-into-separate-modules). Python-specific examples follow.

**Deep call chain detection:**
```python
import json

# ❌ VIOLATION: Deep call chain (must trace through 4 functions)
def process_data(data):
    return finalize_data(data)

def finalize_data(data):
    return apply_rules(data)

def apply_rules(data):
    return validate_data(data)

def validate_data(data):
    return data if data.get('valid') else None

# ✅ CORRECT: Flat orchestration (clear flow)
def validate_data(data):  # type: ignore[no-redef]
    return data if data.get('valid') else None

def apply_business_rules(data):
    # Actual transformation logic here
    return {**data, 'processed': True}

def format_output(data):
    # Actual formatting logic here
    return json.dumps(data)

def aggregate_user_metrics(data):
    # Clear orchestration with explicit steps
    if not validate_data(data):
        return None

    processed = apply_business_rules(data)
    formatted = format_output(processed)
    return formatted

metrics_json = aggregate_user_metrics({'valid': True})
assert json.loads(metrics_json) == {'valid': True, 'processed': True}
```

**When NOT to extract:**

- Functionality is truly domain-specific
- Only used in test code

**Examples:**

**Avoid this (deep nesting, duplication violates metrics):**
```python
# user_processor.py - 4+ levels deep, duplicated logic
def process_user(user_data):
    validated = validate_user_data(user_data)
    formatted = format_user_display(validated)
    final = apply_business_rules(formatted)
    return store_user_result(final)  # 4 levels deep!

def format_phone_number(phone):  # Used in 6+ places - violates 5+ rule
    return phone.replace('-', '').replace('(', '').replace(')', '')

# order_processor.py
def format_phone_number(phone):  # type: ignore[no-redef]  # Duplication!
    return phone.replace('-', '').replace('(', '').replace(')', '')

# inventory_processor.py
def format_phone_number(phone):  # type: ignore[no-redef]  # More duplication!
    return phone.replace('-', '').replace('(', '').replace(')', '')

assert format_phone_number('(123)456-7890') == '1234567890'
```

**Prefer this (progressive extraction applied):**
<!-- not executed: multi-file / cross-module import example -->
<!-- pytest.mark.skip -->
```python
# phone_formatting.py - Extracted once the repetition became a burden
def format_phone_number(phone):
    return phone.replace('-', '').replace('(', '').replace(')', '')

def normalize_phone_digits(phone):
    return ''.join(filter(str.isdigit, phone))

# email_validation.py - Clear purpose from module name
def validate_email_format(email):
    return '@' in email and '.' in email

def extract_domain_from_email(email):
    return email.split('@')[1] if '@' in email else None

# user_data_processing.py
def format_user_display(user_data):
    from phone_formatting import format_phone_number
    clean_phone = format_phone_number(user_data.get('phone', ''))
    return f"{user_data['name']} - {clean_phone}"

# user_processor.py - Flat structure (depth = 1)
from email_validation import validate_email_format
from user_data_processing import format_user_display

def format_active_user_display(user_data):
    if not validate_email_format(user_data.get('email', '')):
        return None
    if not user_data.get('active'):
        return None
    return format_user_display(user_data)
```

For naming the extracted modules, see [Module Naming Guidelines](../../principles/module_naming.md).

## Use Absolute Imports Only

**STRICT IMPORT POLICY** - Always use absolute imports to maintain clarity and prevent import errors:

- **NEVER use relative imports** (`from .module import function` or `from ..package import module`)
- **Always use absolute imports** (`from package.module import function`)
- **Explicit import paths** make dependencies clear and prevent confusion
- **Relative imports can break when modules are moved or run directly**

**Enforcement Rules:**

- **Any relative import MUST be converted** to absolute import immediately
- **Use full module paths** from the project root or installed packages
- **Import statements should be unambiguous** about their source
- **Avoid import path confusion** that relative imports can cause

**Examples:**

**Avoid this (relative imports):**
<!-- not executed: multi-file / cross-module import example -->
<!-- pytest.mark.skip -->
```python
# In package/submodule/processor.py
from .utils import helper_function          # Bad: relative import
from ..config import settings               # Bad: relative import
from ...main import main_function           # Bad: deeply nested relative import
```

**Prefer this (absolute imports):**
<!-- not executed: multi-file / cross-module import example -->
<!-- pytest.mark.skip -->
```python
# In package/submodule/processor.py
from package.submodule.utils import helper_function    # Good: absolute import
from package.config import settings                    # Good: absolute import
from main import main_function                          # Good: absolute import
```

**Benefits of absolute imports:**

- **Clear dependency tracking**: Easy to see exactly what modules are being used
- **No ambiguity**: Import path is explicit and unambiguous
- **Better refactoring**: Moving files doesn't break import statements
- **Easier debugging**: Import errors point to specific absolute paths
- **IDE support**: Better autocomplete and navigation with absolute paths

## Split a Module on Its Responsibilities

Split a module when it serves more than one purpose: see [Split a Module on Its Responsibilities](../../principles/module_organization.md#split-a-module-on-its-responsibilities) for the language-agnostic rule. The Python examples below show that split.

**Avoid this (one module, six responsibilities):**
<!-- not executed: structural sketch with placeholder bodies -->
<!-- pytest.mark.skip -->
```python
# data_processor.py
def load_data():
    # reads the CSV

def validate_data():
    # checks the schema

def transform_data():
    # converts to the target format

def save_data():
    # writes the result

def generate_report():
    # summarizes the result

def send_email():
    # notifies the recipient
```

**Prefer this (one purpose per module):**
<!-- not executed: structural sketch with placeholder bodies -->
<!-- pytest.mark.skip -->
```python
# data_loader.py
def load_csv_data(file_path):
    # focused on data loading only

# data_validator.py
def validate_schema(data):
    # focused on validation only

# data_transformer.py
def transform_to_format(data, target_format):
    # focused on transformation only

# report_generator.py
def generate_summary_report(data):
    # focused on reporting only

# email_sender.py
def send_notification_email(recipient, content):
    # focused on email sending only

# main_processor.py
from data_loader import load_csv_data
from data_validator import validate_schema
from data_transformer import transform_to_format
from report_generator import generate_summary_report
from email_sender import send_notification_email

def load_csv_and_email_report(file_path):
    data = load_csv_data(file_path)
    validate_schema(data)
    transformed = transform_to_format(data, 'json')
    report = generate_summary_report(transformed)
    send_notification_email('admin@company.com', report)
```

## Directory and Module Naming Guidelines

See [Module Naming Principles](../../principles/module_naming.md) for the language-agnostic naming philosophy, and [Python Module Naming](module_naming.md) for snake_case filename examples.
