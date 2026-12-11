---
paths:
  - "**/*.py"
---

<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# Python-Specific Rules

These are the rules every Python file must satisfy: the shared checklist with Python's numbers filled in, plus the conventions only Python has. Paths are relative to this file inside the guideline repository; from another repository, the guideline root is `coding_guideline/`.

## Conventions

- **Line length**: at most 79 characters (PEP 8)
- **Docstring and comment line length**: at most 72 characters (PEP 8)
- **Imports**: absolute only; a relative import is forbidden
- **Booleans**: a boolean name reads `is_` or `has_` followed by what it asserts
- **Docstrings**: Google style on every public function, class and method, with a runnable `Example:` section
- **Specifications**: state what a unit must satisfy in a form that runs — a table a test reads, a type, a doctest, a property, or a contract — not in prose a reader compares against the code by hand

## Rules

### CRITICAL — Never commit; fix immediately

| ID | Rule | Fix | Checked by |
|----|----|----|----|
| [C1](../../docs/smells/SMELL-C1.md) | A function body holds more than 10 statements. | Split the function by phase, so each responsibility is a function of its own. See [T1: Long Function Decomposition](../../docs/transformations/T1.md). | checker |
| [C3](../../docs/smells/SMELL-C3.md) | A class member is assigned or mutated outside the construction phase, by reassignment, item assignment, augmented assignment or a mutating call. | Set each member once at construction; return data from methods and pass it on as an explicit argument. See [T5: Member Variable Elimination](../../docs/transformations/T5.md). | checker |
| [C4](../../docs/smells/SMELL-C4.md) | A call chain passes through one or more pure delegators, functions that exist only to forward a call, before reaching the code that does real work, spanning 3 or more functions in total. | Flatten the chain into one orchestrator that calls the utility functions directly. See [T4: Call Chain Flattening](../../docs/transformations/T4.md). | checker |

### HIGH — Fix before merging

| ID | Rule | Fix | Checked by |
|----|----|----|----|
| [H1](../../docs/smells/SMELL-H1.md) | A function takes more than 5 parameters. | Split the function by responsibility, or extract an operation applied to each argument alike as a single-argument utility. See [T14: Function Decomposition by Responsibility](../../docs/transformations/T14.md) or [T12: Independent Operation Extraction](../../docs/transformations/T12.md). | checker |
| [H2](../../docs/smells/SMELL-H2.md) | Control flow is nested 3 or more levels deep inside a function, where one level is one fact the reader must hold to know a line runs. | Turn each error condition into an early return at the top of the function, and name a compound condition with a predicate function. See [T3: Deep Nesting Flattening](../../docs/transformations/T3.md). | checker |
| [H3](../../docs/smells/SMELL-H3.md) | A variable is reassigned to hold semantically different data, so its type or its meaning changes across reassignments. | Introduce a new descriptively named variable for each distinct value. See [T7: Variable Purpose Drift Fix](../../docs/transformations/T7.md). | reviewer |
| [H4](../../docs/smells/SMELL-H4.md) | A function name contains `and`, or a function body holds several comment sections naming different phases. | Extract each responsibility into its own function. See [T1: Long Function Decomposition](../../docs/transformations/T1.md). | reviewer |
| [H5](../../docs/smells/SMELL-H5.md) | A class hierarchy has more than 2 levels of inheritance. | Flatten the hierarchy to at most 2 levels, and prefer composition over inheritance. See [T8: Deep Inheritance Flattening](../../docs/transformations/T8.md). | reviewer |
| [H6](../../docs/smells/SMELL-H6.md) | A function's declared dependency is larger than what it uses: an options object groups unrelated parameters, or the function reads only a few fields of a large object it receives. | Pass each parameter explicitly, or pass only the fields the function reads. See [T6: Config Object Decomposition](../../docs/transformations/T6.md) or [T13: Partial Object Usage Fix](../../docs/transformations/T13.md). | reviewer |
| [H7](../../docs/smells/SMELL-H7.md) | A block catching a broad exception type either does nothing or only logs the error without re-raising, so execution continues in an undefined state. | Catch specific exception types; where a broad catch is needed for logging, re-raise the error afterwards. | reviewer |
| [H8](../../docs/smells/SMELL-H8.md) | A function takes a boolean argument that selects between two unrelated logic paths with no shared code between the branches. | Split the function into two functions whose names state each behavior. See [T10: Control Flag Removal](../../docs/transformations/T10.md). | reviewer |
| [H10](../../docs/smells/SMELL-H10.md) | Guard or validation logic is written as an expression instead of as early returns: a ternary with a guard predicate and a constant fallback, a branch chain that only assigns one variable and returns it, or a ternary nested in another ternary. | Convert each guard into an early return, and return directly from each branch. See [T16: Guard Expression to Early Returns](../../docs/transformations/T16.md). | checker |
| [H11](../../docs/smells/SMELL-H11.md) | A function returns a key-value mapping whose keys are a fixed code-time schema rather than runtime data. | Return a record type with named fields, and keep a key-value mapping for keys that are runtime data. See [T17: Schema-Keyed Dict to Record Conversion](../../docs/transformations/T17.md). | checker |
| [H12](../../docs/smells/SMELL-H12.md) | A test's expected value is copied from, or computed by running, the implementation under test, or it is a golden value no human approved as a specification. | Derive the expected value from a source independent of the implementation: a reviewed decision table, a property, a contract or a reference model. | reviewer |
| [H13](../../docs/smells/SMELL-H13.md) | A data-transformation or algorithmic unit over an unbounded or large input domain is specified by example-based cases only, where a universal law or a type could state the general rule. | State the general rule as a property, a contract or a type, and keep two or three examples only as anchors; where no universal law exists, keep the by-example specification. | reviewer |

### MEDIUM — Fix when touching the file

| ID | Rule | Fix | Checked by |
|----|----|----|----|
| [M1](../../docs/smells/SMELL-M1.md) | A variable or a function uses an abbreviation or a single letter instead of a full descriptive name, outside a binding whose every use fits inside one expression. | Use a full descriptive name that states the purpose of the value. | reviewer |
| [M2](../../docs/smells/SMELL-M2.md) | A function inspects the runtime type of an argument to give different behavior per type. | Write one function per type, and let each caller choose the one it needs. See [T9: Type Dispatch Separation](../../docs/transformations/T9.md). | checker |
| [M4](../../docs/smells/SMELL-M4.md) | A literal value appears in code where a name would tell the reader what it means. | Extract the value into a named constant, or into an enumeration when it is one of a fixed set of choices. See [T11: Magic Value Extraction](../../docs/transformations/T11.md). | reviewer |
| [M5](../../docs/smells/SMELL-M5.md) | A function name uses a generic verb prefix — `process`, `handle`, `do`, `run`, `manage`, `execute`, `perform` — without a qualifier naming the specific operation. | Rename the function with a verb that names the exact operation it performs. | reviewer |
| [M6](../../docs/smells/SMELL-M6.md) | An inline comment restates what the adjacent code does or how it works instead of why the decision was made. | Rewrite the comment to state the reasoning the code cannot show, such as a constraint, a tradeoff or a rejected alternative, or delete it when the code already says enough. See [T15: Comment Content Clarification](../../docs/transformations/T15.md). | reviewer |
| [M7](../../docs/smells/SMELL-M7.md) | A module or a directory is named with a generic term — `common`, `shared`, `utils`, `helpers`, `misc`, `base`, `lib`, `core` — that names a category rather than the functionality it holds. | Rename the module or directory after the specific functionality it holds, such as `identity` instead of `common`. | reviewer |

## Deeper references

| Document | When to consult |
|----------|-----------------|
| [Python Guidelines](../../docs/python/README.md) | Find the Python guide and tool setup instructions for a task |
| [Docstrings](../../docs/python/coding/docstrings.md) | When a docstring is required, and how doctests divide work with pytest |
| [Testing](../../docs/python/coding/testing.md) | pytest structure, fixtures, parametrization, mocking |
| [Executable Specifications](../../docs/python/coding/executable_specifications.md) | Which Python instrument states each kind of specification, and where a counterexample search stops working |
