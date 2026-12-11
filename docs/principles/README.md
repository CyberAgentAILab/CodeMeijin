# Shared Clean Code Principles

This directory is the **single source of truth** for the language-agnostic principles that underpin every language guideline in this repository. Each language guide references these principles rather than restating them, so a change made here applies everywhere.

Language-specific rules (line length, imports, type systems, tooling) live in each language's own README.

## Principle Documents

- [Goal](./goal.md) — the goal every principle serves.
- [Cognitive Load](./cognitive_load.md) — the operational definition the size, argument and nesting limits are derived from: what counts as a fact, what encloses a line, and why naming a condition discharges it.
- [Function Design](./function_design.md) — early returns, descriptive naming, single responsibility, size and argument limits.
- [Code Structure](./code_structure.md) — avoiding nested loops and conditionals, classes vs. functions, member-variable communication anti-patterns.
- [Data Shapes](./data_shapes.md) — records vs mappings: when a `dict` is legitimate and when a fixed key set demands a `NamedTuple`/`dataclass`.
- [Input Boundaries](./input_boundaries.md) — where untyped external data enters typed code: one parser per input converts the value to one type or rejects it, and why that parser is not type dispatch.
- [State Modeling](./state_modeling.md) — one closed set of states instead of open types or several flags, records that cannot change, a new value for each state change, and handling every member of a closed set.
- [Module Organization](./module_organization.md) — dependency management, avoiding circular dependencies, extracting common functionality, splitting a module on its responsibilities.
- [Module Naming](./module_naming.md) — avoiding generic module and directory names, semantic domain-focused naming, redundant prefix anti-patterns.
- [Testing](./testing.md) — when to write tests, test structure and naming, mocking external dependencies, test organization.
- [Specification SSoT](./specification_ssot.md) — representing a specification as an implementation-independent, executable single source of truth: the oracle problem, a decision procedure (decision table / property / contract / metamorphic / reference model / type), and the approved human-readable + battle-tested-parser formats.
- [Logging](./logging.md) — logger configuration, log levels, structured logging, and security considerations for log content.

A separate checklist and detection layer maps these principles to concrete violation codes. It links back to the principle each code enforces; this directory does not point at it. That layer also holds every number a code enforces, such as how many steps a function body may hold: these pages state what is counted and why, and the checklist and the smell taxonomy state the limit.

## Core Principles

- **Single Responsibility**: Each function does exactly one thing; each class has exactly one reason to change; each module serves one specific purpose.
- **Aggressive Early Returns**: Use guard clauses to handle edge cases first and eliminate `else` chains, keeping the main logic flat and unindented.
- **Descriptive Names**: Never use abbreviations or unclear names. Prefer long, descriptive names over short, cryptic ones.
- **Small Functions**: Keep functions small, measured in the steps a reader must hold ([what counts](./function_design.md#what-counts-as-one-step)).
- **Explicit Arguments**: Keep the parameter count low; pass values explicitly rather than communicating through shared state.
- **Type and Modular Design**: Use explicit types and give each module one specific purpose, so every unit is independently understandable and testable.

> **Line length is language-specific.** Each language's rule set states its limit, and each language's formatting or tooling guide states how the limit is enforced.

## Forbidden Practices

- ❌ Abbreviations in variable/function names
- ❌ Generic module/directory names (`common`, `shared`, `utils`, `helpers`, `misc`, `base`, `lib`, `core`)
- ❌ Nested if conditions (use early returns)
- ❌ Deep call chains within a function
- ❌ Functions that only delegate to other functions
- ❌ Member variables for communication between methods
- ❌ Hardcoded file paths or environment values
- ❌ Type-based branching that switches behavior on the input type (a parser at an [input boundary](./input_boundaries.md) is not this)

## Encouraged Practices

- ✅ Single-line functions for single operations
- ✅ Early returns with guard clauses
- ✅ Flat orchestration with explicit intermediate values
- ✅ API-style utility functions (independently useful)
- ✅ Explicit argument passing between functions
- ✅ Configuration through parameters or environment variables
- ✅ Progressive extraction of duplicate code
