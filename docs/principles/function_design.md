# Function Design Principles

This document collects the language-agnostic principles for designing clean, maintainable functions. Language-specific guidelines (Python, TypeScript) link back to the relevant section here and add concrete code examples and language-specific rules.

## Use Early Returns to Reduce Nesting

Instead of using multiple conditional blocks that assign a value to a single variable, return the value directly from within each conditional. This makes the code flatter and easier to follow.

**IMPORTANT**: When using aggressive early returns, you never need `else if`/`elif` or `else` statements. Each condition can be independent since successful conditions exit the function immediately.

**Avoid this:**

```
function getValue():
    value = null  # or some default value
    if conditionA():
        value = 'a'
    else if conditionB():
        value = 'b'
    else:
        value = 'c'
    return value
```

**Prefer this (aggressive early returns):**

```
function getValue():
    if conditionA():
        return 'a'
    if conditionB():
        return 'b'
    return 'c'
```

Guard clauses follow the same shape: handle every invalid or special case with an early return at the top, so the main logic runs unindented at the bottom.

**Benefits of aggressive early returns:**

- Eliminates deeply nested conditional chains
- Each condition is independent and self-contained
- Reduces cognitive load by handling edge cases first
- Main logic is clearly separated at the bottom
- No need for complex boolean logic or multiple variables

## Avoid Reassigning Variables to Different Purposes

When a variable is reassigned to serve a **different purpose** within a function, it becomes difficult to track its current state and meaning. Create a new, descriptively named variable for each distinct value instead of reusing an old one. This makes data flow clearer and prevents accidental confusion.

**Avoid this** — the same variable stands for different things at different points:

```
function buildSuffixedNumberString(number):
    # variable changes meaning as it is reassigned
    value = number            # value is a number
    text = toString(value)    # text is a string
    value = text + 'a'        # value is now a string (different purpose!)
    text = text + value       # text changes meaning again
    return text
```

**Prefer this** — each variable has a single, clear purpose:

```
function buildSuffixedNumberString(number):
    numberAsString = toString(number)
    stringWithSuffix = numberAsString + 'a'
    combinedString = numberAsString + stringWithSuffix
    return combinedString
```

The key rule is **semantic consistency**: a variable should always represent the same concept.

### Acceptable: Reassignment in a Transformation Pipeline

Reassignment *is* acceptable when the variable represents the **same concept** being progressively transformed — its semantic purpose never changes, only its state:

```
data = load_data()
data = clean_data(data)
data = normalize_data(data)
# 'data' always means "the dataset", just in successive states
```

Contrast this with the anti-pattern above, where a variable comes to mean something different at each step (number → string → length). The distinction is meaning, not the act of reassigning: same concept across steps is fine; changing concept is not. Prefer descriptive intermediate names instead when each stage has distinct significance or you need to reference an earlier stage.

## Use Descriptive, Unabbreviated Names

**As a rule, do not use abbreviations or single letters for variable names.** Choose clear and descriptive names for variables and functions. Every abbreviation forces the reader to decode the intended meaning, and that cost accumulates with each variable. The real problem is not name length — it is a name whose contents the reader cannot infer.

**Required naming patterns:**

- Variables: `descriptiveNoun` (e.g., `userProfileImage`, `calculationResult`)
- Functions: `verbDescriptiveNoun` (e.g., `calculateFinalValue`, `parseConfigurationFile`)
- Booleans: `isDescriptive` or `hasDescriptive` (e.g., `isValidConfiguration`, `hasRequiredFields`)

The specific abbreviations to avoid differ by language and ecosystem; see the language guidelines for the concrete forbidden lists.

### Exception: single-expression scope

A short or single-letter name is acceptable **only** when the variable's binding and *every* use are contained within a single expression — comprehensions, generator expressions, lambdas, and (in TypeScript) expression-bodied arrow functions. The source data sits right beside the name, so the reader can infer its contents without looking elsewhere.

Within that single expression the name's *form* is not judged at all — even an abbreviation from the language-specific forbidden lists is acceptable there, because the co-located source makes its contents inferable. Those forbidden-abbreviation lists apply to **statement-level** bindings — regular variables, the parameters of statement-bodied functions, and `for`-loop targets — not to a name confined to one expression, including a lambda or expression-bodied-arrow parameter.

```python
values = [1, 2, 3, 4]
words = ["ok", "fine", "hi"]

squares = [value * value for value in values]   # descriptive — always fine
cubes = [v ** 3 for v in values]                # short `v` — also fine within one expression
total = sum(v * v for v in values)              # fine: generator expression
longest = max(words, key=lambda w: len(w))      # fine: a lambda is a single expression

assert squares == [1, 4, 9, 16]
assert cubes == [1, 8, 27, 64]
assert total == 30
assert longest == "fine"
```

The exception stops at the edge of that single expression. Statement-level `for` loops, block-bodied arrow functions, and any variable read across multiple statements all require full descriptive names, because the reader can no longer see the binding and every use at a glance:

<!-- pytest-codeblocks:cont -->
```python
running_total = 0
for value in values:        # NOT `for v in values:` — a statement-level loop, not a single expression
    running_total += value

assert running_total == 10
```

The test is whether the reader can infer the variable's contents, not how long the name is: a single expression makes the contents self-evident; spanning multiple statements does not.

## Single Responsibility Principle

Each function should do one thing well, and each class should have one reason to change. Large functions that handle multiple responsibilities should be broken down into smaller, focused functions. This makes code easier to understand, test, and maintain.

If you cannot state the one thing a function does, it does more than one. Use this test when no smell ID matches what you see.

Merging functions into one large function does not remove their complexity. It moves the complexity inside the function. Each independent condition in a function can double the number of paths that a reader and a test suite must account for, so M conditions give up to 2^M paths. A short function has few enough paths that its behavior stays enumerable.

The pattern is to extract each distinct responsibility (validation, calculation, formatting, saving, ...) into its own well-named function, then compose them in a small orchestration function:

```
function calculateAverage(data):
    return sum(data) / length(data)

function formatResult(average):
    return "Average: " + round(average, 2)

function saveToFile(content, filename):
    writeFile(filename, content)

function saveFormattedReport(data):
    average = calculateAverage(data)
    formattedResult = formatResult(average)
    saveToFile(formattedResult, 'result.txt')
    return average
```

**Benefits of following this principle:**

- **Easier testing**: Each function can be tested independently
- **Better reusability**: Small functions can be reused in different contexts
- **Clearer intent**: Function names clearly communicate what each piece does
- **Easier debugging**: Problems can be isolated to specific functions
- **Simpler maintenance**: Changes to one responsibility don't affect others

## Keep Functions and Classes Small

**STRICT SIZE LIMITS** - These are hard requirements, not suggestions:

- **Functions**: MUST stay within the function-size limit, counted in steps in the body (what a step is — see [What Counts as One Step](#what-counts-as-one-step) below)

**Enforcement Rules:**

- **Any function over the limit MUST be refactored** using the Single Responsibility Principle
- **Extract helper functions** with descriptive names for each distinct responsibility
- **Every function over that limit is a violation** that must be fixed immediately

### What Counts as One Step

The limit counts **steps in the function body** — the things a reader walks through to
understand the function. One step is one unit of work, with two qualifications:

- **Prose costs nothing.** A doc comment, a bare string literal, and an ordinary comment
  are text placed in the source for the reader, not steps. Charging the quoted form would
  make the count depend on which punctuation the author chose. Text a program computes as
  it runs — an interpolated string — is not prose: computing it is a step.
- **A nested definition costs one.** A function or class defined inside the body costs the
  reader its name, not the steps behind it — exactly as a call to something defined
  elsewhere does. A nested function's body is measured on its own, against the same
  limit. A class body has no count of its own: each method in it is a function body,
  measured on its own.

Nothing else needs a rule, because nothing else is a step. The signature line, a
decorator, a closing delimiter, a blank line, and the wrapping a formatter chose for one
long call are **absent from a step count** rather than exempted from it.

That last one is the point of counting steps: the count is **invariant under
reformatting**. One call written flat costs the same as the same call split one argument
per line, so a formatter can never push a function over the limit, and hand-packing lines
can never bring one under it. What changes the count is changing the work.

**Key Principle:** Well-documented code with extensive comments and documentation is encouraged and doesn't count against the limit.

**Function Size Examples:**

- Over the limit = VIOLATION - Must extract helper functions
- The top third of the limit = Acceptable - Consider if it can be smaller
- The middle third = Good - Ideal size for most functions
- The bottom third = Excellent - Single responsibility achieved
- One step = Perfect - Single-purpose functions

**Single-Line Functions Are Encouraged:**

Single-line functions are not only acceptable but often ideal for achieving single responsibility and improving readability. Don't hesitate to create functions with just one line of code.

**Benefits of single-line functions:**

- **Crystal clear purpose**: Function name describes exactly what the single operation does
- **Excellent testability**: Easy to write focused unit tests
- **Perfect reusability**: Can be used anywhere that specific operation is needed
- **Zero complexity**: No branching or multiple concerns to track
- **Self-documenting**: Function name serves as inline documentation

**Breaking Down Large Functions:**

1. **Identify distinct responsibilities** (data processing, validation, formatting, etc.)
2. **Extract each responsibility** into a separate function with a descriptive name
3. **Apply the Single Responsibility Principle** - each function should do exactly one thing
4. **Compose the original function** by calling the extracted helper functions

## Function Arguments Limits

**STRICT ARGUMENT LIMITS** - These are hard requirements:

- **Functions**: MUST stay within the parameter limit
- **Never exceed the parameter limit** - any function above it must be refactored

**Why too many arguments is harmful:**

Each added parameter multiplies the combinations of input states the function can receive, so the space that must be reasoned about and tested grows exponentially. This makes the function's behavior hard to verify and hard to read at a glance. A function that demands many inputs can also only be called where all of those inputs are already available, so the more parameters it takes, the fewer contexts can satisfy it — reducing reusability. (Callers must also remember argument order, making incorrect calls likely.) This state-space explosion — not merely the inconvenience of ordering arguments — is the primary reason to keep the parameter count low.

**Enforcement Rules:**

- **Any function above the parameter limit MUST be refactored** immediately
- **DO NOT group arguments unless they are really constants** - avoid artificial parameter objects
- **Improve code design** rather than bundling arguments together

**Refactoring Strategies for Too Many Arguments:**

1. **Split complex functions** into smaller, focused functions with fewer responsibilities
2. **Extract helper functions** that operate on local state or single concerns
3. **Apply Single Responsibility Principle** - functions doing too much often need too many parameters
4. **Use dependency injection** for configuration and external dependencies

**Why artificial grouping reduces flexibility:**

Bundling unrelated parameters into a single config/options object may reduce the argument count on paper, but it creates poor design:

- **System-wide dependencies**: Multiple unrelated parts of code depend on the same config structure
- **Rigid coupling**: Cannot modify or extend the config without potentially breaking other components
- **Reduced modularity**: Changes to one part affect unrelated functionality
- **Harder maintenance**: Adding new parameters requires coordinating changes across multiple consumers

Prefer splitting a function with too many arguments into several focused functions composed by a small orchestrator, rather than hiding the parameters inside a grouping object.

## Accept Specific Types (No Type-Based Dispatch)

**STRICT TYPE ENFORCEMENT** - These are hard requirements for function signatures:

- **Functions MUST accept specific, single data types** - never switch behavior based on the input type
- **Callers are responsible** for converting data to the correct type before calling
- **Clear function signatures** prevent ambiguity and improve maintainability

**Enforcement Rules:**

- **Any function that branches on the input type MUST be refactored** - the function should only accept one specific type
- **Type conversion belongs in the caller**, not inside the function
- **Function signatures should be unambiguous** - one function, one input type expectation
- **If multiple types are needed, create separate functions** for each type

The mechanism that signals a violation differs by language (for example, runtime `isinstance()` checks in Python versus TypeScript type guards); see the language guidelines for detection details. The rule is the same: one function, one input type.

### Exception: Parsing at an Input Boundary

A function that converts untrusted external data — a value just returned by a JSON decoder, for example — also inspects runtime types, but it is not type dispatch. Its parameter is an uninspected value, and every path either returns one single output type or raises an error. Its caller has no more type information than it has, so there is no caller to move the conversion to. Such a parser is allowed at an input boundary. A function that gives different results for different input types remains a violation. [Input Boundaries](./input_boundaries.md) states the distinction, the reasons, and examples of both.

### Exception: Inspecting a Variant of a Named Family

When a caller already knows the concrete input type, it can call a function for that type directly. Combining those functions behind a type check hides the choice inside the callee.

Some programs pass variants around as members of one family, such as the nodes of a syntax tree, the tokens of a lexer, or the shapes of a drawing. A program walking a syntax tree may know only that a node is a statement. Splitting the operation into one function per statement type would require the caller to identify the variant before choosing a function. The exception lets the function that receives the statement perform that inspection.

The exception holds only when all three of these are true:

- **The family has a name.** The parameter's declared type must be a shared base type or a named union alias, optionally combined with an absent value. Requiring a name makes the author identify the concept that the variants share. Reviewers can look up the named type and judge whether the variants belong to that concept. A tool can verify the naming requirement from the parameter declaration alone. Dispatch on variants listed directly in the declaration falls under the general rule, even when those variants form one concept.
- **The variants form one concept.** The inspected types are variants of the concept the family names. A broad interface that unrelated types happen to share, such as "any sequence" or "anything iterable", is not a family, and inspecting whether it holds a list or a tuple remains a violation. A tool cannot decide this from the declaration, because most languages cannot mark a family as closed, so the reviewer decides it.
- **The caller sees one contract.** Every path either returns one output type or raises an error, so a caller does not need to know which variant was inspected to use the result. An absent value is part of that contract. For example, a function can return the name a syntax-tree node calls, or an absent value when the node contains no such name.

A parser differs on one point. A parser that returns an absent value for invalid input replaces the invalid input with a default, which [Input Boundaries](./input_boundaries.md) forbids; it raises instead.

**Benefits of specific type requirements:**

- **Clear function contracts**: No ambiguity about what the function expects
- **Easier testing**: Only need to test one input type per function
- **Better error messages**: Clear failure when the wrong type is passed
- **Simplified logic**: No branching based on input type
- **Easier debugging**: No need to trace through type-checking logic

## Return New Values Instead of Modifying Arguments

**Never modify a mutable argument.** Always return the result as a new value.

Some languages can signal mutation intent through the type system (for example C++ `T&` versus `const T&`); many cannot. From the call site, `process(data)` looks identical whether it mutates `data` internally or not — the caller cannot tell without reading the implementation. Returning a new value makes the data flow explicit.

**Avoid this** — silent in-place mutation the caller cannot see:

```
function append_summary(records, summary):
    records.append(summary)      # mutates the caller's list in place

function normalize_scores(scores):
    for index in range(length(scores)):
        scores[index] = scores[index] / 100   # invisible side-effect on caller's data
```

**Prefer this** — return a new value:

```
function append_summary(records, summary):
    return records + [summary]

function normalize_scores(scores):
    return [score / 100 for score in scores]
```

**Why this matters:**

- The call site `result = process(data)` makes the data flow obvious; a silent mutation does not
- Mutating arguments creates hidden coupling between caller and callee
- Returned values compose naturally into pipelines and orchestrators

## Function Composition and Orchestration

**FLAT COMPOSITION PRINCIPLE** - Compose functions explicitly rather than creating deep call chains.

### Avoid Deep Call Chains

**STRICT RULE**: Functions should NOT primarily exist to call other project functions. Each function should perform actual work, not just delegate to another function which delegates to another.

Deep call chains force developers to jump through multiple files to understand what happens:

```
function processUserData(users):
    return formatResults(users)   # what happens? must open file

function formatResults(users):
    return transformUsers(users)  # what happens? must open file

function transformUsers(users):
    return filterActiveUsers(users)  # what happens? must open file

function filterActiveUsers(users):
    return [user for user in users if user.isActive]  # finally, actual logic!
```

To understand `processUserData`, you must read 4 files. The call-chain limit is violated: the work sits at the end of a chain of functions that only forward the call.

**Prefer flat orchestration** — a single orchestrator that calls independently useful utilities directly, exposing the data flow through named intermediate values:

```
function buildPermissionMap(users):
    # explicit orchestration - clear data flow
    activeUsers = filterActiveUsers(users)
    transformedUsers = applyUserTransforms(activeUsers)
    formattedResults = formatAsJson(transformedUsers)
    return formattedResults
```

You can see the entire flow immediately, and each function performs real work.

### API-Style Module Design

**DESIGN PRINCIPLE**: Modules should contain independently useful functions, not just functions that call each other.

Think of your modules like a well-designed standard library (numpy, pathlib, lodash):

- Each function is **independently useful**
- Functions accept data and **transform it directly**
- Functions **don't primarily chain to other project functions**
- You can call any function without deep knowledge of the codebase

A chain-heavy module where each function merely delegates to the next creates unnecessary indirection; prefer a module of small functions that each perform actual work.

### Orchestration vs. Utility Functions

**TWO TYPES OF FUNCTIONS:**

1. **Utility Functions** (API-style):
   - Perform actual work on data
   - Independently useful and reusable
   - Can be called from anywhere
   - Examples: `filterActiveUsers()`, `formatAsJson()`, `calculateAverage()`

2. **Orchestration Functions** (composition):
   - Compose utilities into workflows
   - Contain explicit intermediate values
   - Show clear data flow
   - Examples: `summarizeUserActivity()`, `aggregateMetricReport()`

Aim for a balance: a thin layer of orchestration functions composing a rich set of reusable utilities. Avoid the anti-pattern of "all orchestration, no utilities," where every function only calls the next one down a chain.

### Benefits of Flat Composition

- **Readable data flow**: See the entire workflow without jumping files
- **Easy debugging**: Inspect intermediate values at each step
- **Clear dependencies**: Import statements show what utilities you're using
- **Reusable utilities**: Small, focused functions work like standard-library functions
- **Testable components**: Each utility is independently testable
- **Maintainable code**: Changes to utilities don't affect orchestration logic
