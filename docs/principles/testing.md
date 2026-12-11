# Testing Principles

This document collects the language-agnostic principles for testing. Language-specific guidelines (Python, TypeScript) link back to the relevant section here and add concrete test examples and language-specific tooling.

## Testing Objectives

Testing serves four primary objectives:

1. **Verify Correctness**: Ensure functions produce expected outputs for given inputs
2. **Enable Confident Refactoring**: Change implementation safely knowing tests will catch breaks
3. **Document Expected Behavior**: Tests serve as executable documentation
4. **Catch Regressions**: Prevent old bugs from reappearing

## Derive Tests from the Specification, Not the Implementation

A test is a program that checks whether an implementation meets its
**specification** — the statement of what the function must do, written
independently of how it does it. If no specification exists, a test can only
check that "the implementation agrees with the implementation": it pins the
current behavior, so it passes even when that behavior is wrong. Such a test is
a *trace* of the implementation, not a verification of it.

**Rule: write the specification first, then derive the test from it.**

1. Before writing a test, state in words what the unit must do — its inputs, its
   outputs, and the guarantees that connect them. This is the specification.
2. Derive each test case from a line of that specification. The expected value
   in an assertion must come from the specification (a known-correct value
   computed independently), never from re-running or re-expressing the code
   under test.
3. Keep the mapping visible: one specification line should correspond to one (or
   a few) focused assertions.

### Specification-to-assertion table

Make the derivation explicit by mapping each specification line to the assertion
that checks it:

| Specification (what the unit must guarantee) | Assertion (derived from the spec) |
| --- | --- |
| A neutral head on the camera axis looks straight at the camera | `assert gaze == normalize(camera_centre - head)` |
| With the camera at the world origin, the world and camera frames coincide | `assert world_gaze == camera_frame_gaze` |
| An empty input produces an empty result | `assert result == []` |
| A withdrawal of a negative amount is rejected | `assert raises(ValueError, lambda: withdraw(-5))` |

Each expected value is computed from the specification (here, from geometry and
from the definition of an empty result), so the assertion fails if the
implementation is wrong.

### The write-alike anti-pattern

The most common way a test silently degrades into an implementation trace is a
**write-alike reference**: the "expected" value is produced by re-applying the
same formula the code under test uses.

```
# ❌ Write-alike: expected re-expresses the implementation's own steps.
expected = to_world(convert(to_camera(head)))   # same steps as the function
assert function(head) == expected               # passes even if those steps are wrong

# ✅ Spec-derived: expected comes from an independent statement of the result.
# Spec: a neutral head on the camera axis looks straight at the camera.
expected = normalize(camera_centre - head)      # from geometry, not from convert()
assert function(head) == expected
```

If the shared formula is wrong, the write-alike reference is wrong the same way
and the test still passes — exactly the failure this principle guards against.

### Checking that a test really depends on the specification

To confirm a test is spec-derived rather than a trace, **mutate the
implementation** (e.g. flip a sign or a transpose) and confirm the test fails. A
spec-derived test fails on a wrong implementation; a write-alike often does not.

> This principle pairs with the verification discipline for AI-generated code:
> an assistant writes tests by reading the *implementation*, so tests that are
> not anchored to a specification tend to ratify a wrong implementation rather
> than catch it.

## Testing Strategy for Small Functions

Our strict design guidelines (a small function-size limit, single responsibility, progressive extraction) create many small, focused functions. This requires a pragmatic tiered testing approach to balance thoroughness with maintainability.

### Tier 1: Public APIs (MUST Test Directly)

**Always write direct tests for:**

- Functions exposed to other modules (public APIs)
- Entry points to functionality
- Functions that hold business logic
- Functions that will be called by external code

**Why:** Public APIs define your contract with callers. Tests document how to use them and prevent breaking changes.

### Tier 2: Private Helpers (Pragmatic Approach)

**Test indirectly (through public API) if:**

- Simple transformation or formatting
- Only called by one tested public function
- No complex logic or edge cases
- Straightforward behavior easily verified through caller

**Test directly if:**

- Contains critical business logic (validation rules, calculations, security)
- Has complex edge cases worth documenting in tests
- Reused in multiple places across the codebase
- Coverage report shows untested branches
- Failure would cause significant problems

### Tier 3: Use Coverage to Verify

Even when testing primarily through public APIs, verify all code paths are covered by running the test suite with coverage reporting enabled.

**Coverage-driven decisions:**

- If private function has untested branches → Add test case to public API OR test directly
- If edge case can't be triggered through public API → Test the private function directly
- If coverage is low → Either add tests or remove unused code

### Decision Tree

```
Is it a public API?
├─ Yes → Test directly (Tier 1)
└─ No (private helper)
   ├─ Is it critical logic? (security, money, data integrity)
   │  └─ Yes → Test directly (Tier 2)
   ├─ Does it have complex edge cases?
   │  └─ Yes → Test directly (Tier 2)
   ├─ Is it reused in multiple places?
   │  └─ Yes → Test directly (Tier 2)
   └─ Is it simple formatting/transformation?
      └─ Yes → Test indirectly through caller (Tier 2)
```

### Benefits of Tiered Approach

**Efficiency:**

- Focus testing effort on critical and complex code
- Avoid redundant tests for simple helpers
- Reduce test maintenance burden

**Coverage:**

- Public API tests verify integration
- Direct tests for critical/complex logic
- Coverage reports catch gaps

**Maintainability:**

- Tests focus on behavior, not implementation
- Can refactor private helpers without breaking tests
- Clear testing priorities

## What to Test

Cover three categories of inputs for every unit under test:

1. **Happy Path (Normal Cases)**: Typical, valid inputs that exercise the primary behavior.
2. **Edge Cases (Boundary Conditions)**: Zero, maximum, minimum, empty, and other boundary values.
3. **Error Cases (Invalid Inputs)**: Inputs that must be rejected, verifying the correct error is raised.

## Where Expected Values Come From (Test Oracles)

Every assertion needs an *oracle* — the source of its expected value. The oracle
must be independent of the implementation under test, or the test degrades into a
**tautology** that certifies the very bugs it should catch (a test whose expected
value is copied from the implementation's own output verifies nothing). How to
choose and represent an implementation-independent, executable specification —
decision tables, properties, contracts, metamorphic relations, reference models,
and types — is covered in
[Specification as a Single Source of Truth](./specification_ssot.md).

## Test Structure (AAA Pattern)

**Arrange-Act-Assert** — Structure all tests with these three clear sections:

```
test calculate_total_price:
    # Arrange - Set up test data
    base_price = 100
    tax_rate = 0.1

    # Act - Execute the function being tested
    total = calculate_total_price(base_price, tax_rate)

    # Assert - Verify the result
    assert total == 110
```

**Benefits:**

- Clear separation of setup, execution, and verification
- Easy to understand test logic
- Simple to debug when tests fail

## Test Naming Conventions

Name each test so it reads as a specification of what is verified and the expected outcome:

```
test_<function_name>_<scenario>_<expected_outcome>
```

**Guidelines:**

- Descriptive names explain both what is tested and the expected result (e.g. `test_calculate_discount_with_valid_inputs_returns_correct_amount`, `test_validate_email_with_invalid_format_raises_error`).
- Avoid vague or generic names (`test_format`, `test_user`) that do not communicate the scenario.
- Give every test a docstring or description explaining what is being tested.

## Test Isolation and Independence

**CRITICAL RULE**: Tests must not depend on each other or share state.

- Do not rely on test execution order — a test must pass whether run alone or in any sequence.
- Avoid shared mutable state (module-level lists, globals) that one test mutates and another reads.
- Make each test self-contained: construct its own inputs and set up its own preconditions.

## Mocking External Dependencies

**NEVER make real external calls in tests** — Mock databases, APIs, file systems, and network calls.

- Replace external collaborators with test doubles so tests are deterministic and fast.
- Assert on the interactions that matter (that the dependency was called with the expected arguments).
- Isolate the unit under test from infrastructure so failures point to your code, not the environment.

## Fixtures for Test Setup

Use fixtures (or the equivalent setup mechanism) to share common setup code across tests:

- Provide reusable sample data or prepared resources (temporary directories, seeded objects).
- Keep setup out of individual tests so each test focuses on behavior, not boilerplate.
- Ensure fixtures clean up after themselves so they do not leak state between tests.

## Parametrized Tests

Use parametrization to test multiple input combinations efficiently:

- Express one behavior as a table of `(inputs, expected)` rows instead of duplicating test bodies.
- Each row runs as an independent case, so a single failing combination is reported precisely.
- Prefer parametrization over loops inside a test, which obscure which input failed.

## Test Organization

- **One test file per source file**: mirror the source layout so tests are easy to locate (e.g. `user_service` → `test_user_service`).
- **Group related tests**: collect tests for the same unit or concern together (in a class or describe block) with a clear group name.

## Coverage Requirements

Measure coverage as part of the test run. Set the minimum overall coverage in the coverage tool's configuration, so the build fails when coverage drops below it. Public APIs and critical business logic are tested directly ([Tier 1](#tier-1-public-apis-must-test-directly)), whatever the overall number.

## Common Testing Anti-Patterns to Avoid

- **Tracing the implementation (write-alike tests)**: Computing the expected value by re-applying the code's own formula verifies only that the code equals itself; derive expected values from the specification instead (see [Derive Tests from the Specification](#derive-tests-from-the-specification-not-the-implementation)).
- **Testing implementation details**: Asserting on internal mechanics (e.g. inspecting source for a specific operator) makes tests fragile; test observable behavior instead.
- **Multiple assertions testing different things**: One test that checks several unrelated behaviors is hard to diagnose; give each behavior its own focused test.
- **Tests that depend on external state**: Relying on files, environment, or services outside the test makes results non-deterministic; supply the state the test needs.
- **Tautological tests (oracle taken from the code under test)**: If the expected value is copied from the implementation's output, or is a snapshot no human ever approved as specification, the test locks in bugs instead of catching them. Derive the expected value from an implementation-independent specification — see [Specification as a Single Source of Truth](./specification_ssot.md).

## Benefits of Good Testing Practices

- **Confidence**: Refactor and add features without fear
- **Documentation**: Tests show how code should be used
- **Debugging**: Failing tests pinpoint exact problem
- **Quality**: Catch bugs before production
- **Design**: Writing testable code leads to better design
- **Maintenance**: Tests prevent regressions during updates
