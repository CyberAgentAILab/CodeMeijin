<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# Code Smell Taxonomy

Code smells ranked by severity with concrete detection triggers. AI agents should pattern-match against these triggers during code review and generation.

Every smell has a page of its own, named by its ID, so a reader who follows a rule opens only that rule. The tables below link each one.

`uv run python -m rule_documents` generates these pages. Each page's heading and its `**Severity:**`, `**Trigger:**`, `**Threshold:**`, `**Applies to:**` and `**How to fix:**` paragraphs come from `rules/quality_rules.json` and the language files beside it. The rest of the page comes from `rules/taxonomy/SMELL-<ID>_prose.md`, and the text above the tables below comes from `rules/taxonomy_prose.md`. To change a page, edit those files and run the command again.

## Severity Levels

| Level | Meaning | Action |
|-------|---------|--------|
| **CRITICAL** | Never commit code with this smell | Fix immediately before any other work |
| **HIGH** | Reduces maintainability and collaboration | Fix before merging |
| **MEDIUM** | Reduces readability and long-term health | Fix when touching the file |

## Smells

### CRITICAL — Never commit; fix immediately

| ID | Smell | Trigger | Fixed by |
|----|----|----|----|
| [C1](SMELL-C1.md) | Oversized Function | A function body holds more than `statement_limit` statements. | [T1](../transformations/T1.md) |
| [C2](SMELL-C2.md) | retired | — | — |
| [C3](SMELL-C3.md) | Mutable Member State | A class member is assigned or mutated outside the construction phase, by reassignment, item assignment, augmented assignment or a mutating call. | [T5](../transformations/T5.md) |
| [C4](SMELL-C4.md) | Deep Call Chain | A call chain passes through one or more pure delegators, functions that exist only to forward a call, before reaching the code that does real work, spanning `chain_limit` or more functions in total. | [T4](../transformations/T4.md) |

### HIGH — Fix before merging

| ID | Smell | Trigger | Fixed by |
|----|----|----|----|
| [H1](SMELL-H1.md) | Excessive Arguments | A function takes more than `parameter_limit` parameters. | [T14](../transformations/T14.md), [T12](../transformations/T12.md) |
| [H2](SMELL-H2.md) | Deep Nesting | Control flow is nested `nesting_limit` or more levels deep inside a function, where one level is one fact the reader must hold to know a line runs. | [T3](../transformations/T3.md) |
| [H3](SMELL-H3.md) | Variable Purpose Drift | A variable is reassigned to hold semantically different data, so its type or its meaning changes across reassignments. | [T7](../transformations/T7.md) |
| [H4](SMELL-H4.md) | Single Responsibility Violation | A function name contains `and`, or a function body holds several comment sections naming different phases. | [T1](../transformations/T1.md) |
| [H5](SMELL-H5.md) | Deep Inheritance | A class hierarchy has more than `depth_limit` levels of inheritance. | [T8](../transformations/T8.md) |
| [H6](SMELL-H6.md) | Artificial Parameter Grouping | A function's declared dependency is larger than what it uses: an options object groups unrelated parameters, or the function reads only a few fields of a large object it receives. | [T6](../transformations/T6.md), [T13](../transformations/T13.md) |
| [H7](SMELL-H7.md) | Exception Swallowing | A block catching a broad exception type either does nothing or only logs the error without re-raising, so execution continues in an undefined state. | — |
| [H8](SMELL-H8.md) | Boolean Control Flag | A function takes a boolean argument that selects between two unrelated logic paths with no shared code between the branches. | [T10](../transformations/T10.md) |
| [H10](SMELL-H10.md) | Guard Logic as Expression | Guard or validation logic is written as an expression instead of as early returns: a ternary with a guard predicate and a constant fallback, a branch chain that only assigns one variable and returns it, or a ternary nested in another ternary. | [T16](../transformations/T16.md) |
| [H11](SMELL-H11.md) | Schema-Keyed Dict Return | A function returns a key-value mapping whose keys are a fixed code-time schema rather than runtime data. | [T17](../transformations/T17.md) |
| [H12](SMELL-H12.md) | Tautological Test (Oracle from the Implementation) | A test's expected value is copied from, or computed by running, the implementation under test, or it is a golden value no human approved as a specification. | — |
| [H13](SMELL-H13.md) | Extensional-Only Specification | A data-transformation or algorithmic unit over an unbounded or large input domain is specified by example-based cases only, where a universal law or a type could state the general rule. | — |

### MEDIUM — Fix when touching the file

| ID | Smell | Trigger | Fixed by |
|----|----|----|----|
| [M1](SMELL-M1.md) | Abbreviated Names | A variable or a function uses an abbreviation or a single letter instead of a full descriptive name, outside a binding whose every use fits inside one expression. | — |
| [M2](SMELL-M2.md) | Type Dispatch | A function inspects the runtime type of an argument to give different behavior per type. | [T9](../transformations/T9.md) |
| [M3](SMELL-M3.md) | Missing Type Annotations | A function is missing a parameter type or a return type annotation. | — |
| [M4](SMELL-M4.md) | Magic Values | A literal value appears in code where a name would tell the reader what it means. | [T11](../transformations/T11.md) |
| [M5](SMELL-M5.md) | Vague Function Name | A function name uses a generic verb prefix — `process`, `handle`, `do`, `run`, `manage`, `execute`, `perform` — without a qualifier naming the specific operation. | — |
| [M6](SMELL-M6.md) | What/How Comment | An inline comment restates what the adjacent code does or how it works instead of why the decision was made. | [T15](../transformations/T15.md) |
| [M7](SMELL-M7.md) | Generic Module or Directory Name | A module or a directory is named with a generic term — `common`, `shared`, `utils`, `helpers`, `misc`, `base`, `lib`, `core` — that names a category rather than the functionality it holds. | — |
