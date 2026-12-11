# Python Logging Best Practices

This document outlines best practices for implementing logging in Python projects.

## Table of Contents

- [Basic Setup](#basic-setup)
- [Log Levels](#log-levels)
- [Best Practices](#best-practices)
- [Configuration Examples](#configuration-examples)
- [Production Setup](#production-setup)
- [Common Pitfalls](#common-pitfalls)

## Basic Setup

### Use the `logging` Module

Always use Python's built-in `logging` module instead of print statements:

```python
import logging

# Configure at module level
logger = logging.getLogger(__name__)

assert isinstance(logger, logging.Logger)
assert logger.name == __name__
```

### Early Configuration

Configure logging early in your application lifecycle:

```python
import logging.config

# In main.py or app initialization
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ],
    # force=True closes any handlers already on the root logger and installs
    # these, so re-running never leaks handlers or stacks duplicates.
    force=True,
)

root_logger = logging.getLogger()
assert root_logger.level == logging.INFO
assert len(root_logger.handlers) == 2
```

## Log Levels

For the language-agnostic guide to what each level means and when to use it, see [Log Levels](../../principles/logging.md#log-levels). Python's `logging` module provides `DEBUG`, `INFO`, `WARNING`, `ERROR`, and `CRITICAL`:

| Level | Example |
|-------|---------|
| **DEBUG** | `logger.debug("Processing item %s", item_id)` |
| **INFO** | `logger.info("User %s logged in successfully", username)` |
| **WARNING** | `logger.warning("API rate limit approaching: %d requests remaining", remaining)` |
| **ERROR** | `logger.error("Failed to connect to database: %s", error)` |
| **CRITICAL** | `logger.critical("Out of memory, shutting down")` |

## Best Practices

### 1. Use Named Loggers

Create loggers with module names for better organization:

```python
import logging

# Good
logger = logging.getLogger(__name__)

# Avoid
logger = logging.getLogger()  # root logger

assert logging.getLogger(__name__).name == __name__
```

### 2. Lazy String Formatting

Use lazy formatting to avoid string construction when not needed:

```python
import logging
import unittest
logger = logging.getLogger(__name__)
username = "alice"
action = "checkout"

with unittest.TestCase().assertLogs(logger, level="INFO") as captured:
    # Good - only formats if log level is enabled
    logger.info("User %s performed action %s", username, action)

    # Avoid - always constructs string
    logger.info(f"User {username} performed action {action}")

# Both produce the same text; only the lazy call keeps the template and
# arguments apart until a handler needs the message.
assert [record.getMessage() for record in captured.records] == [
    "User alice performed action checkout",
    "User alice performed action checkout",
]
assert captured.records[0].args == ("alice", "checkout")
assert captured.records[1].args == ()
```

### 3. Include Context

Add relevant context to log messages:

```python
import logging
import unittest
logger = logging.getLogger(__name__)
order_id = "ORD-1001"
user_id = "user-42"

with unittest.TestCase().assertLogs(logger, level="INFO") as captured:
    # Good
    logger.info("Processing order %s for user %s", order_id, user_id)

    # Less helpful
    logger.info("Processing order")

assert [record.getMessage() for record in captured.records] == [
    "Processing order ORD-1001 for user user-42",
    "Processing order",
]
```

### 4. Exception Logging

Log exceptions with their stack trace and context — see [Log Exceptions With Stack Trace and Context](../../principles/logging.md#log-exceptions-with-stack-trace-and-context). In Python, use `logger.exception()` (or `exc_info=True`) inside an exception handler:

```python
import logging
import unittest
logger = logging.getLogger(__name__)

def parse_quantity(text):
    return int(text)

with unittest.TestCase().assertLogs(logger, level="ERROR") as captured:
    try:
        parse_quantity("ten")
    except ValueError as error:
        logger.exception("Failed to parse quantity")  # Includes stack trace
        # or
        logger.error("Failed to parse quantity: %s", error, exc_info=True)

assert [record.getMessage() for record in captured.records] == [
    "Failed to parse quantity",
    "Failed to parse quantity: invalid literal for int() with base 10: 'ten'",
]
assert all(record.levelno == logging.ERROR for record in captured.records)
assert all(
    record.exc_info is not None and record.exc_info[0] is ValueError
    for record in captured.records
)
```

### 5. Don't Log Sensitive Data

Never log passwords, tokens, or personal information — see [Never Log Sensitive Data](../../principles/logging.md#never-log-sensitive-data):

```python
import logging
import unittest
logger = logging.getLogger(__name__)
user_id = "user-42"
password = "<password>"

with unittest.TestCase().assertLogs(logger, level="INFO") as captured:
    # Good
    logger.info("User authentication successful for user_id=%s", user_id)

    # Dangerous
    logger.info("User logged in with password: %s", password)

good_message, dangerous_message = [
    record.getMessage() for record in captured.records
]
assert good_message == "User authentication successful for user_id=user-42"
assert password not in good_message
assert password in dangerous_message  # the secret now sits in every log sink
```

### 6. Use Structured Logging

Consider structured logging for better parsing:

```python
import logging
import json

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            'timestamp': self.formatTime(record),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if hasattr(record, 'user_id'):
            log_entry['user_id'] = record.user_id
        return json.dumps(log_entry)

# Usage
logger = logging.getLogger(__name__)
logger.info("Action performed", extra={'user_id': '12345'})

# Exercise the formatter directly to verify its JSON output
formatter = JsonFormatter()
record = logging.LogRecord(
    name='myapp',
    level=logging.INFO,
    pathname='example.py',
    lineno=1,
    msg='Action performed',
    args=(),
    exc_info=None,
)
record.user_id = '12345'
parsed_entry = json.loads(formatter.format(record))
assert parsed_entry['message'] == 'Action performed'
assert parsed_entry['level'] == 'INFO'
assert parsed_entry['user_id'] == '12345'
```

## Configuration Examples

### Simple Configuration

```python
import logging

# Basic configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force=True,  # apply even if logging was already configured elsewhere
)

logger = logging.getLogger(__name__)

assert logging.getLogger().level == logging.INFO
```

### File and Console Output

```python
import logging

# Configure multiple handlers
logger = logging.getLogger('myapp')
logger.setLevel(logging.DEBUG)

# File handler
file_handler = logging.FileHandler('app.log')
file_handler.setLevel(logging.INFO)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.DEBUG)

# Formatters
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# Add handlers to logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)

assert logger.level == logging.DEBUG
assert len(logger.handlers) == 2
assert file_handler.level == logging.INFO
assert console_handler.level == logging.DEBUG
```

## Production Setup

### Dictionary-Based Configuration

```python
import logging.config

LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'detailed': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        },
        'simple': {
            'format': '%(levelname)s - %(message)s'
        },
    },
    'handlers': {
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'app.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'detailed',
            'level': 'INFO',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
            'level': 'DEBUG',
        },
        'error_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'errors.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 3,
            'formatter': 'detailed',
            'level': 'ERROR',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
    'loggers': {
        'myapp.critical': {
            'handlers': ['console', 'file', 'error_file'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

# Apply configuration
logging.config.dictConfig(LOGGING_CONFIG)

# Use in your modules
logger = logging.getLogger(__name__)

critical_logger = logging.getLogger('myapp.critical')
assert critical_logger.level == logging.ERROR
assert critical_logger.propagate is False
assert logging.getLogger().level == logging.INFO
```

### Environment-Based Configuration

```python
import os
import logging

# Set log level based on environment
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()

logging.basicConfig(
    # Unknown level names fall back to INFO rather than crashing; force=True
    # re-applies config even if a library already called basicConfig.
    level=getattr(logging, log_level, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    force=True,
)

# Production vs Development settings
if os.getenv('ENVIRONMENT') == 'production':
    # Disable debug logging in production
    logging.getLogger().setLevel(logging.INFO)
else:
    # Enable debug logging in development
    logging.getLogger().setLevel(logging.DEBUG)

expected_level = logging.INFO if os.getenv('ENVIRONMENT') == 'production' else logging.DEBUG
assert logging.getLogger().level == expected_level
```

## Common Pitfalls

### 1. Avoid Using Root Logger Directly

```python
import unittest

# Capturing on the root logger also sees the named logger's record,
# because records propagate up to the root.
with unittest.TestCase().assertLogs(level="INFO") as captured:
    # Bad
    import logging
    logging.info("This goes to root logger")

    # Good
    import logging
    logger = logging.getLogger(__name__)
    logger.info("This goes to named logger")

assert [record.name for record in captured.records] == ["root", __name__]
```

### 2. Don't Configure Logging in Libraries

Libraries should not configure logging - let the application do it (see [Do Not Configure Logging in Libraries](../../principles/logging.md#do-not-configure-logging-in-libraries)). In Python, obtain a named logger and never call `basicConfig` in library code:

```python
import unittest

# In library code - Good
import logging
logger = logging.getLogger(__name__)

def library_function():
    logger.debug("Library function called")

with unittest.TestCase().assertLogs(logger, level="DEBUG") as captured:
    library_function()
assert [record.getMessage() for record in captured.records] == [
    "Library function called",
]

# In library code - Bad
import logging
logging.basicConfig(level=logging.DEBUG, force=True)  # Don't do this in libraries

# Importing the library has now replaced the application's root
# configuration.
assert logging.getLogger().level == logging.DEBUG
```

### 3. Avoid Expensive Operations in Log Messages

Guard expensive work behind a level check (see [Guard Expensive Operations in Log Calls](../../principles/logging.md#guard-expensive-operations-in-log-calls)). In Python, use `logger.isEnabledFor()`:

```python
import logging
import unittest
logger = logging.getLogger(__name__)
data = {"key": "value"}
serialization_calls: list[object] = []

def expensive_serialization_function(x):
    serialization_calls.append(x)
    return str(x)

# assertNoLogs sets the logger to INFO for the block, so DEBUG is
# disabled.
with unittest.TestCase().assertNoLogs(logger, level="INFO"):
    # Bad - function called even if debug logging is disabled
    logger.debug("Data: %s", expensive_serialization_function(data))
    calls_without_guard = len(serialization_calls)

    # Good - check log level first
    if logger.isEnabledFor(logging.DEBUG):
        logger.debug("Data: %s", expensive_serialization_function(data))
    calls_with_guard = len(serialization_calls) - calls_without_guard

assert calls_without_guard == 1
assert calls_with_guard == 0
```

### 4. Don't Use % Formatting in Log Messages

```python
import logging
import unittest
logger = logging.getLogger(__name__)
username = "alice"

with unittest.TestCase().assertLogs(logger, level="INFO") as captured:
    # Bad
    logger.info("User %s logged in" % username)

    # Good
    logger.info("User %s logged in", username)

bad_record, good_record = captured.records
assert (
    bad_record.getMessage()
    == good_record.getMessage()
    == "User alice logged in"
)
# Only the good record keeps the template, so log tools can group
# every login under one message instead of one message per user.
assert bad_record.msg == "User alice logged in"
assert good_record.msg == "User %s logged in"
```

## Testing with Logging

### Capture Logs in Tests

```python
import logging
import unittest
from unittest.mock import patch

class TestLogging(unittest.TestCase):
    def test_function_logs_correctly(self):
        with self.assertLogs('mymodule', level='INFO') as cm:
            my_function_that_logs()

        self.assertIn('Expected log message', cm.output[0])

def my_function_that_logs():
    logging.getLogger('mymodule').info('Expected log message')

suite = unittest.TestLoader().loadTestsFromTestCase(TestLogging)
result = unittest.TextTestRunner(verbosity=0).run(suite)
assert result.testsRun == 1  # guard against vacuous success when 0 tests run
assert result.wasSuccessful()
```

## Integration Examples

### Flask Application

<!-- not executed: requires the Flask library -->
<!-- pytest.mark.skip -->
```python
import logging
from flask import Flask

app = Flask(__name__)

# Configure logging
if not app.debug:
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s %(message)s'
    )

logger = logging.getLogger(__name__)

@app.route('/')
def index():
    logger.info("Index page accessed")
    return "Hello World"
```

### Django Application

```python
# In settings.py
from typing import Any

LOGGING: dict[str, Any] = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'django.log',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file'],
        'level': 'INFO',
    },
}

assert LOGGING['root']['level'] == 'INFO'
assert LOGGING['handlers']['file']['filename'] == 'django.log'
assert LOGGING['formatters']['verbose']['style'] == '{'
```

## Conclusion

Proper logging is essential for debugging, monitoring, and maintaining Python applications. Follow these best practices to implement effective logging that helps rather than hinders your development and operations workflow.

Remember:

- Use named loggers with `__name__`
- Choose appropriate log levels
- Include relevant context
- Configure logging early
- Never log sensitive information
- Use lazy string formatting
- Test your logging configuration
