<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-M2: Type Dispatch

**Severity:** MEDIUM — Fix when touching the file.

**Trigger:** A function inspects the runtime type of an argument to give different behavior per type.

**How to fix:** Write one function per type, and let each caller choose the one it needs. See [T9: Type Dispatch Separation](../transformations/T9.md).

The inspection is `isinstance()` in Python and a type guard in TypeScript.

```python
# VIOLATION: function handles multiple input types internally
def process(data):
    if isinstance(data, list):
        return sum(data) / len(data)
    elif isinstance(data, dict):
        return sum(data.values()) / len(data)


assert process([2, 4, 6]) == 4
assert process({'a': 2, 'b': 4}) == 3
```

```typescript
// VIOLATION: type guard changes behavior inside the function
function process(data: number[] | Record<string, number>): number {
    if (Array.isArray(data)) {
        return data.reduce((s, v) => s + v, 0) / data.length;
    }
    const values = Object.values(data);
    return values.reduce((s, v) => s + v, 0) / values.length;
}
```

**Not a violation:** a parser at an input boundary. Its parameter is an uninspected value from outside the program, such as the result of `json.loads`, and every path either returns one single output type or raises. It has one output type, so there is no per-type behavior to split, and its caller holds the same uninspected value, so there is no caller to move the conversion to.

```python
import json


def parse_integer_field(value: object, field_name: str) -> int:
    # bool is a subclass of int, so reject it before the int check.
    if isinstance(value, bool):
        raise ValueError(f"{field_name} is not an integer: {value!r}")
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        raise ValueError(f"{field_name} is not an integer: {value!r}")
    return int(value)


assert parse_integer_field(json.loads('"7"'), "count") == 7
```

The deciding question: does every path end in the same output type, or in an error? See [Input Boundaries](../principles/input_boundaries.md).

**Not a violation:** inspecting which variant of a named type family the function received, when all three conditions hold.

- The parameter names the family with a base type such as `ast.expr` or a named union alias. It may also accept an absent value, as in `ast.expr | None`.
- The variants form one concept. Dispatching on list versus tuple through a broad `Sequence` parameter remains a violation.
- Every path returns one output type or raises an error. The output type may include an absent value such as `None`.

When the caller knows only the family's type, splitting the function by variant moves the same inspection to the caller.

```python
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Circle:
    radius: float


@dataclass(frozen=True)
class Square:
    side: float


type Shape = Circle | Square


def area(shape: Shape) -> float:
    match shape:
        case Circle(radius=radius):
            return math.pi * radius**2
        case Square(side=side):
            return side**2


assert area(Square(side=3)) == 9
assert area(Circle(radius=1)) == math.pi
```

`Circle` and `Square` are both shapes. A caller that already knows the concrete type can call the corresponding area function directly, as in [T9](../transformations/T9.md). For that caller, placing both operations behind a type check hides a choice it can already make.

The `Shape` alias states that the function treats both variants as shapes. Reviewers can look up the alias and judge whether the variants belong to that concept. A tool can verify the naming requirement from the parameter annotation alone. Dispatch on variants listed directly in the annotation, as in `shape: Circle | Square`, falls under the general rule even when they form one concept. See [Inspecting a Variant of a Named Family](../principles/function_design.md#exception-inspecting-a-variant-of-a-named-family).

**What the checker decides:** in Python, the checker reads the annotation of
each parameter passed to the built-in `isinstance()` or matched by a class
pattern. It resolves the callable through Python's implicit built-in name
and direct imports, including import aliases. It reports a missing
annotation, `Any`, and a union written out in the annotation. For a parser
(a parameter annotated `object`), it also reports a return annotation
naming more than one type, `None` included. The reviewer decides whether a
named family's members are variants of one concept and whether a parser
returns a default where it must raise.

**Why it's harmful:** Ambiguous function signatures are harder to reason about and test. Each caller must understand all branches.

**Guideline:** [Principle](../principles/function_design.md#accept-specific-types-no-type-based-dispatch) — examples: [Python](../python/coding/function_design.md#function-arguments-must-accept-specific-types) | [TypeScript](../typescript/coding/function_design.md#function-arguments-must-accept-specific-types)
