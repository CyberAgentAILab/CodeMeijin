# Formatting and Style Guidelines

This document covers code formatting standards, style requirements, and automated quality enforcement tools.

## Line Length Limits (PEP 8 Compliance)

[`rules/python.json`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/rules/python.json) states the line length for code and for docstrings and
comments, under `conventions`. A line longer than the limit must be
refactored.

A descriptive name that pushes a line over the limit signals a design
problem: a function that follows the Single Responsibility Principle has a
short, concrete name. Decompose the function before you shorten its names.

**Examples:**

**Avoid this (line too long indicates design issues):**
<!-- not executed: signature-only illustration -->
<!-- pytest.mark.skip -->
```python
def process_user_authentication_with_database_validation_and_session_creation(username, password, database_connection, session_manager):
    # 124 characters - indicates function does too much
    pass
```

**Prefer this (proper design with focused responsibilities):**
```python
def authenticate_user(username, password, database_connection):
    # 61 characters - single responsibility
    return database_connection.validate_credentials(username, password)

def create_user_session(user_id, session_manager):
    # 49 characters - single responsibility
    return session_manager.create_session(user_id)

def authenticate_with_credentials(username, password, database_connection,
                                  session_manager):
    # Properly split across lines if needed
    if authenticate_user(username, password, database_connection):
        return create_user_session(username, session_manager)
    return None


from types import SimpleNamespace

fake_database = SimpleNamespace(
    validate_credentials=lambda username, password: password == "secret"
)
fake_session_manager = SimpleNamespace(
    create_session=lambda user_id: f"session-{user_id}"
)

assert authenticate_user("alice", "secret", fake_database) is True
assert create_user_session("alice", fake_session_manager) == "session-alice"
assert authenticate_with_credentials(
    "alice", "secret", fake_database, fake_session_manager
) == "session-alice"
assert authenticate_with_credentials(
    "alice", "wrong", fake_database, fake_session_manager
) is None
```

**Line Breaking Guidelines:**

- **Break after operators and commas**
- **Align continuation lines with opening delimiter**
- **Use parentheses for implicit line continuation**
```python
some_function = lambda *args: args
argument_one, argument_two, argument_three, argument_four = 1, 2, 3, 4
condition_one, condition_two = True, True
condition_three, condition_four = True, False

# Good line breaking
result = some_function(argument_one, argument_two,
                      argument_three, argument_four)

# Good operator breaking
if (condition_one and condition_two and
    condition_three and condition_four):
    pass

assert result == (1, 2, 3, 4)
```

## Code Quality Tools and Enforcement

- **ruff** checks the line length and the docstring length. Set its
  `line-length` and `max-doc-length` to the values in [`rules/python.json`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/rules/python.json).
- **The `check-quality` checker** detects guideline violations. The
  [tool manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md)
  explains how to run it and configure thresholds and rule levels.
