# Python Clean Code Guidelines

Use this guide to apply the [Shared Clean Code Principles](../principles/README.md)
to Python code. Start with those principles for the rules and their reasons;
use the pages below for Python examples and tool configuration.

## Guidelines Documentation

| When you need to… | Read |
|---|---|
| Design a function: choose names, parameters, returns, and responsibilities | [Function Design](coding/function_design.md) |
| Reduce nesting or decide between classes and functions | [Code Structure](coding/code_structure.md) |
| Separate configuration, organize imports, or split a module | [Module Organization](coding/module_organization.md) |
| Name a module or directory by its domain responsibility | [Module Naming](coding/module_naming.md) |
| Format code and configure the line-length check | [Formatting and Style](coding/formatting_and_style.md) |
| Decide what to test and organize pytest tests | [Testing](coding/testing.md) |
| Choose an executable specification and its Python tool | [Executable Specifications](coding/executable_specifications.md) |
| Decide when to write a docstring and how to include doctests | [Docstrings](coding/docstrings.md) |

## Operations Documentation

Use [Logging](operations/logging.md) to configure application loggers, record
context and exceptions, and capture logs in tests.

## Tool Setup

Follow [Formatting and Style](coding/formatting_and_style.md#code-quality-tools-and-enforcement)
for the line-length check and the guideline quality checker.
Use [Testing](coding/testing.md) for pytest configuration and fixtures.
