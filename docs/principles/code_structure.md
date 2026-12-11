# Code Structure Principles

Language-agnostic principles for structuring code, managing complexity, and designing classes effectively.

## Constant Configuration vs. Artificial Grouping

**CRITICAL DISTINCTION** - Understanding when to use classes vs. when to avoid parameter grouping:

| | Constant Configuration (GOOD - use a class) | Artificial Grouping (AVOID - don't bundle parameters) |
|---|---|---|
| Purpose | Values shared by several methods of one class for the same purpose | Unrelated parameters bundled only to reduce the argument count |
| Runtime mutability | Set once at construction and never changed during the object's lifetime | Operational values that are not truly constant and may vary per call |
| Scope | One class | Several unrelated parts of the code |
| Code change impact | Low: only one class needs an update | High: every consumer needs a coordinated update |
| Coupling | Local cohesion within one class | A system-wide dependency that reduces flexibility |
| Examples | A delimiter, an encoding, an API endpoint | A config object with mixed operational parameters |

**Key Principle: Flexibility**
The reason to avoid artificial grouping is to improve flexibility. When artificial data group classes are used among several different parts in the code, you will not be able to easily modify their members without coordinating changes across multiple unrelated components.

## When to Use Classes

**CLASS USAGE CRITERIA** - Guidelines for deciding when to group functions into a class:

- **Group functions into a class only if you can reduce the number of constant parameters to pass**
- **Member variables MUST be constant** - set once at construction and never modified
- **Variables MUST be passed between member functions as their arguments** - never use member variables for communication
- **If you don't need to pass any constant member variables, isolate the function from the class**

**Why constant members matter — referential transparency:** When every member is fixed at construction, each method is referentially transparent with respect to the instance: its result is a function of its arguments plus construction-time constants, so any call expression can be replaced by its value without changing program behavior. A single mutated member destroys this property for every method that reads it — the same call now returns different results depending on which methods ran before, and readers must reconstruct the full call history to know what any method does.

**Memoization is not a reason to mutate members.** Do not hand-roll a cache as a mutable member dict — use `functools.cache` or `functools.lru_cache` on a function instead. The stdlib decorators provide the same amortization without introducing a mutable member, and they cannot drift into the communication anti-pattern below.

**Decision Framework:**

1. **Use a class** when multiple functions share the same constant configuration or state
2. **Use separate functions** when each function operates independently
3. **Avoid classes** that exist only to group unrelated functions together
4. **Member variables represent shared constant state only** - never temporary data or communication between methods

**When explicit argument passing is required:**

- Any data that flows between methods during processing
- Intermediate results from one method to another
- Return values that become inputs to other methods
- Any non-constant state or temporary variables

### Anti-Pattern: Member Variable Communication

**NEVER use member variables to pass data between member functions** - this creates hidden dependencies and makes state tracking impossible.

The harmful pattern initializes member variables to empty/null in the constructor, has one method assign them, and another method read them:

```
# Anti-pattern: methods communicate through mutable member state
class BadProcessor:
    temp_data = null   # set by load, read by process
    result    = null   # set by process, read by get_result

    load(filename):  temp_data = read(filename)
    process():       requires temp_data; result = transform(temp_data)
    get_result():    requires result; return result
```

Instead, return data from each function and pass it explicitly as an argument to the next:

```
# Preferred: explicit data flow, no shared mutable state
load(filename) -> raw_data
transform(raw_data) -> result

load_and_transform(filename):
    raw_data = load(filename)
    return transform(raw_data)
```

**Why this anti-pattern is harmful:**

- **Hidden dependencies**: Methods depend on specific call order
- **Impossible to test**: Cannot test methods in isolation
- **State tracking nightmare**: Member variables change unpredictably
- **Race conditions**: Multiple calls can interfere with each other
- **Debugging hell**: Cannot trace data flow between methods

**Good class usage** groups methods around shared constant configuration (for example an HTTP client holding a base URL and timeout used by every request method). **Avoid** a class that only bundles unrelated functions with no shared constant state — those should be separate, standalone functions.

## Module Boundaries

The single-responsibility principle that governs a function also governs a module. Where a function packages one operation behind a name, a module packages a set of interdependent functions behind a **minimal, stable public interface**. This is the same trade the class-vs-functions rules make, one level up: raise cohesion inside the boundary, lower coupling across it.

**When to collect functions into a module:**

- Several functions share a common data structure or domain concern, so they naturally change together
- Changing one of them consistently forces changes to the others — grouping keeps that change local
- The group has a clear, nameable responsibility distinct from the rest of the codebase

The deciding question is not "do these call each other" but "do these **change together**." Put functions that change for the same reason inside one boundary; separate functions that change for different reasons, so a single change touches a single module. This is information hiding: the module hides the decision most likely to change behind an interface that does not.

**Design rules for a module boundary:**

- **Expose only what callers need.** Keep implementation functions internal; the language guides show the mechanism (a naming convention, a non-exported binding, a private field).
- **Keep the public interface stable.** Callers outside the module must not need to change when its internals change — that stability is the entire payoff of drawing the boundary.
- **Pass data across the boundary explicitly** as arguments and return values, never through shared mutable state — the same rule as [Member Variable Communication](#anti-pattern-member-variable-communication), applied between modules.
- **Keep cross-module dependencies one-directional and acyclic.** If two modules depend on each other, neither can be understood, tested, or replaced alone; merge them or extract the shared part into a third module they both depend on.

Name the module for the specific responsibility it holds, following the [module naming principles](./module_naming.md) — a precise name is itself a boundary, pushing unrelated code back out.

## Inline Comments

Write inline comments only when they explain *why* a decision was made — not *what* the code does or *how* it works. Well-named functions and variables already express what and how; a comment that restates them is noise.

**Deletion test:** Would removing this comment force a reader to reverse-engineer a non-obvious decision? If no → delete it. If yes → keep it and write the reasoning, not the mechanics.

**What belongs in a comment:**

- Business constraints or legal requirements
- Technical tradeoffs that favor a non-obvious approach
- Workarounds for external bugs or library quirks
- Rejected alternatives with the reason they failed

Comments that narrate the code (`# check if user is active`, `# multiply score by 1.5`) fail the deletion test — the code already says this. Replace them with reasoning that isn't visible in the code, such as the business rule behind a magic number:

```
# 2025-Q1 marketing requirement: retained users receive a 50% score bonus,
# capped at 100 per the scoring system's maximum value spec
return min(user.score * 1.5, 100)
```

If you cannot write the *why* without just restating the code, delete the comment entirely.
