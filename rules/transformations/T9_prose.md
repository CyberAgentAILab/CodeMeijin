**Problem:** A single function with multiple input types hides which logic runs for which input. Callers must understand all branches even when they only use one. Each branch cannot be tested in isolation.

**Solution:** Create a separate, focused function for each input type. Let callers choose the function that matches their data. Each function has a clear, single-type contract.

**Not applicable to:** a parser at an input boundary, which inspects the type of an uninspected external value and either returns one single output type or raises. It has no per-type functions to split into. See [Input Boundaries](../principles/input_boundaries.md). Nor to a function that inspects which variant of a named family it received, such as a syntax-tree node declared as `ast.stmt`: its caller holds only the family's type, so a per-variant function would move the same inspection into the caller. See [Inspecting a Variant of a Named Family](../principles/function_design.md#exception-inspecting-a-variant-of-a-named-family).

**Guideline:** [Python Function Design](../python/coding/function_design.md#function-arguments-must-accept-specific-types) | [TypeScript Function Design](../typescript/coding/function_design.md#function-arguments-must-accept-specific-types)

## Python

```python
# BEFORE: one function handling two unrelated input shapes
def compute_average_t9_before(data):
    if isinstance(data, list):                    # ← VIOLATION: type dispatch
        return sum(data) / len(data)
    elif isinstance(data, dict):
        values = list(data.values())
        return sum(values) / len(values)


assert compute_average_t9_before([2, 4, 6]) == 4.0
assert compute_average_t9_before({'a': 10, 'b': 20}) == 15.0
```

```python
# AFTER: one function per input type; each is independently callable and testable
def average_of_list(numbers):
    return sum(numbers) / len(numbers)


def average_of_dict_values(named_values):
    values = list(named_values.values())
    return sum(values) / len(values)


assert average_of_list([2, 4, 6]) == 4.0
assert average_of_dict_values({'a': 10, 'b': 20}) == 15.0
```

## TypeScript

```typescript
// BEFORE: union type forces the function to handle two unrelated shapes
function computeAverageT9Before(data: number[] | Record<string, number>): number {
    if (Array.isArray(data)) {                          // ← VIOLATION: type guard dispatch
        return data.reduce((sum, v) => sum + v, 0) / data.length;
    }
    const values = Object.values(data);
    return values.reduce((sum, v) => sum + v, 0) / values.length;
}
```

```typescript
// AFTER: one function per input type; callers pick the right function
function averageOfList(numbers: number[]): number {
    return numbers.reduce((sum, v) => sum + v, 0) / numbers.length;
}

function averageOfDictValues(namedValues: Record<string, number>): number {
    const values = Object.values(namedValues);
    return values.reduce((sum, v) => sum + v, 0) / values.length;
}
```
