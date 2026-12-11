# Module Organization Principles

This document covers language-agnostic best practices for organizing code into modules, managing dependencies, and creating maintainable project structures. Language-specific guidelines link back to the relevant sections here.

## Avoid Hardcoding Environment-Dependent Values

**STRICT ENVIRONMENT INDEPENDENCE** - Code must not contain hardcoded environment-specific values:

- **Never hardcode file paths, URLs, or system-specific configurations**
- **Use configuration files, environment variables, or parameters** for environment-dependent values
- **Code should work across different machines and environments** without modification
- **Hardcoded values create deployment failures** and reduce code portability

**Enforcement Rules:**

- **Any hardcoded file path, URL, or system value MUST be externalized** immediately
- **Use relative paths or configuration-based absolute paths**
- **Pass environment-dependent values as function parameters**
- **Store configuration in dedicated config files or environment variables**

**Example (pseudocode):**

```
# Avoid: hardcoded absolute path specific to one machine
function loadData():
    return read("/Users/john/Documents/data.csv")

# Prefer: file path passed as parameter
function loadData(filePath):
    return read(filePath)
```

**Better alternatives for environment-dependent values:**

1. **Configuration files** - store paths, URLs, and directories in a dedicated config file (YAML, JSON, etc.) and load them at startup.
2. **Environment variables** - read deployment-specific values (database URLs, API endpoints) from the environment.
3. **Relative paths** - resolve paths relative to the current working directory or the module's own location rather than absolute machine paths.

**Benefits of avoiding hardcoded values:**

- **Portability**: Code works across different machines and environments
- **Flexibility**: Easy to switch between development, testing, and production
- **Security**: Sensitive values like API keys stay out of source code
- **Maintainability**: Configuration changes don't require code modifications
- **Testing**: Easy to use test-specific configurations and mock data

## Avoid Circular Dependencies Between Modules

**STRICT MODULE INDEPENDENCE** - Modules must not create circular import dependencies:

- **Modules MUST NOT import from modules that import them back**
- **Design clear hierarchical dependency structure** with one-way imports
- **Shared functionality belongs in separate utility modules**
- **Circular dependencies cause import errors** and complicate testing

**Enforcement Rules:**

- **Any circular import dependency MUST be refactored** immediately
- **Create utility modules for shared functionality**
- **Use dependency injection** to break circular dependencies
- **Design clear module hierarchy** with base → utility → application layers

**Example (pseudocode):**

```
# Avoid: circular dependency
# file: user_manager       imports get_user_orders from order_manager
# file: order_manager      imports get_user_data   from user_manager

# Prefer: clear hierarchy with a shared base utility
# file: database_access (base utility - no dependencies)
function fetch_user(user_id): ...
function fetch_orders_for_user(user_id): ...

# file: user_manager (application layer - uses the base utility)
# imports fetch_user, fetch_orders_for_user from database_access

# file: order_manager (application layer - uses the base utility)
# imports fetch_orders_for_user from database_access
```

**Benefits:**

- **Prevents import errors**: No circular import failures at runtime
- **Clearer architecture**: Obvious dependency hierarchy and data flow
- **Easier testing**: Modules can be tested in isolation
- **Better maintainability**: Changes don't cascade through circular references

## Extract Uniformly Available Functionality into Separate Modules

**DUAL PURPOSE PRINCIPLE** - Extract common functionality to achieve both component reusability and flat code structure:

**Purpose 1: Create Useful, Accessible Components**

- **Make functionality accessible** from any part of the codebase
- **Improve code efficiency** by eliminating duplication
- **Create concise implementations** with single sources of truth

**Purpose 2: Maintain Flat Code Structure**

- **Improve code tracking** - clear dependency paths without hierarchies
- **Enhance readability** - obvious import relationships
- **Boost testability** - isolated components can be tested independently

**PROGRESSIVE EXTRACTION** - Use these criteria to decide when to create separate modules:

- **Simple operations used in few places**: Keep inline - extraction may be premature
- **Configurable values or application rules**: Extract at the first use, for maintainability
- **Repeated functionality**: Extract once the repetition creates a maintenance burden - evaluate if the functionality is truly common

**Extract Early When:**

- **Contains configurable values** (rates, thresholds, constants that may change)
- **Implements application rules** that may evolve (validation logic, calculation methods)
- **Has environment dependencies** (file paths, API endpoints, system configurations)
- **Complex algorithms** (even if used only once)
- **External integrations** (API calls, database queries, third-party services)

**Keep Inline When:**

- **Simple, stable operations** (basic string operations, basic math, formatting)
- **Context-specific logic** (UI formatting, display-only transformations)
- **One-time transformations** (data parsing for specific use case)

**Call Depth Limits (STRICT ENFORCEMENT):**

**Within a single function:**

- **≥3 levels of nested function calls** → VIOLATION - Extract intermediate layers
- **Example violation**: `process(transform(validate(data)))` (3 levels)
- **Prefer**: Explicit intermediate variables showing each step

**Across module imports:**

- **≥4 levels of import dependency chains** → VIOLATION - Extract common utilities
- **Example violation**: main → processor → transformer → validator → utils (5 levels)

**Function call chains (ANTI-PATTERN):**

- **Functions that only call one other function** → ANTI-PATTERN - Remove indirection
- **Example violation**: `format_data(data)` whose whole body is `return apply_formatting(data)` (just delegates)
- **Prefer**: Either merge functions or have the orchestrator call utilities directly

**Class inheritance:**

- **Inheritance deeper than the depth limit** → VIOLATION - Flatten with composition and utilities

**Deep call chain detection (pseudocode):**

```
# VIOLATION: deep call chain (must trace through 4 functions)
function process_data(data):      return finalize_data(data)
function finalize_data(data):     return apply_rules(data)
function apply_rules(data):       return validate_data(data)
function validate_data(data):     return data if data.valid else null

# CORRECT: flat orchestration (clear flow)
function validate_data(data):        return data if data.valid else null
function apply_business_rules(data): return data with processed = true
function format_output(data):        return serialize(data)

function aggregate_user_metrics(data):
    if not validate_data(data): return null
    processed = apply_business_rules(data)
    formatted = format_output(processed)
    return formatted
```

**When NOT to extract:**

- Functionality is truly domain-specific
- Only used in test code

For how to name the modules you extract, see the [Module Naming Principles](module_naming.md).

**Benefits of progressive metric-driven extraction:**

**Component Reusability Benefits:**

- **Accessible from anywhere**: Utilities available to all modules
- **Efficient code**: Eliminates duplication systematically
- **Consistent behavior**: Single implementation ensures uniformity

**Flat Structure Benefits:**

- **Easy tracking**: Clear import statements show all dependencies
- **Improved readability**: Obvious relationships between modules
- **Enhanced testability**: Each utility tested in isolation
- **Measurable improvement**: Can track depth reduction over time

## Split a Module on Its Responsibilities

Each module serves one specific purpose. A module that has grown hard to read has
usually taken on a second purpose, and the seam between the two is where to split
it: each half then has a purpose a reader can name, and a name that states it.

- **Split a module when it serves more than one purpose**
- **Give each module a clear, specific responsibility**, and a name that states it
- **Prefer composition over large monolithic files**

**Modular Design Benefits:**

- **Improved reusability**: Small modules can be imported and reused across projects
- **Easier testing**: Each module can be tested independently
- **Better maintainability**: Changes are isolated to specific modules
- **Clearer dependencies**: Import statements show exactly what's being used
- **Faster development**: Well-designed modules become building blocks

**Example (pseudocode):**

```
# Avoid: monolithic file mixing many responsibilities
# data_processor: load_data, validate_data, transform_data,
#                 save_data, generate_report, send_email

# Prefer: focused single-purpose modules
# data_loader:       load_csv_data(file_path)
# data_validator:    validate_schema(data)
# data_transformer:  transform_to_format(data, target_format)
# report_generator:  generate_summary_report(data)
# email_sender:      send_notification_email(recipient, content)

# main_processor: orchestrates the focused modules
function load_csv_and_email_report(file_path):
    data = load_csv_data(file_path)
    validate_schema(data)
    transformed = transform_to_format(data, "json")
    report = generate_summary_report(transformed)
    send_notification_email("admin@company.com", report)
```
