**Problem:** A large parameter count is often a symptom that the function does too much. Each group of parameters serves a different internal operation; combining them into one function makes the signature unreadable and the logic hard to test in isolation.

**Solution:** Identify the distinct responsibilities and split the function along those boundaries. Each resulting function takes only the parameters it needs. See [T1: Long Function Decomposition](T1.md) for the decomposition pattern.

## Python

```python
# BEFORE: 6 parameters across two unrelated responsibilities (validate + format)
def validate_and_format_t14_before(
    age: int,
    min_age: int,
    max_age: int,
    first_name: str,
    last_name: str,
    department: str,
) -> str:
    if age < min_age or age > max_age:
        raise ValueError(f"Age {age} out of range [{min_age}, {max_age}]")
    return f"{first_name} {last_name} — {department}"


assert validate_and_format_t14_before(30, 18, 65, "Ann", "Lee", "Sales") == "Ann Lee — Sales"

out_of_range_error = None
try:
    validate_and_format_t14_before(10, 18, 65, "Ann", "Lee", "Sales")
except ValueError as error:
    out_of_range_error = error
assert out_of_range_error is not None
```

```python
# AFTER: split by responsibility — each function takes only what it needs
def validate_age(age: int, min_age: int, max_age: int) -> None:
    if age < min_age or age > max_age:
        raise ValueError(f"Age {age} out of range [{min_age}, {max_age}]")

def format_report_header(first_name: str, last_name: str, department: str) -> str:
    return f"{first_name} {last_name} — {department}"


# The caller calls each function with only the parameters it needs.
validate_age(30, 18, 65)
assert format_report_header("Ann", "Lee", "Sales") == "Ann Lee — Sales"

out_of_range_error = None
try:
    validate_age(10, 18, 65)
except ValueError as error:
    out_of_range_error = error
assert out_of_range_error is not None
```

## TypeScript

```typescript
// BEFORE: 6 parameters across two unrelated responsibilities (validate + format)
function validateAndFormatT14Before(
    age: number,
    minAge: number,
    maxAge: number,
    firstName: string,
    lastName: string,
    department: string,
): string {
    if (age < minAge || age > maxAge) {
        throw new Error(`Age ${age} out of range [${minAge}, ${maxAge}]`);
    }
    return `${firstName} ${lastName} — ${department}`;
}
```

```typescript
// AFTER: split by responsibility — each function takes only what it needs
function validateAge(age: number, minAge: number, maxAge: number): void {
    if (age < minAge || age > maxAge) {
        throw new Error(`Age ${age} out of range [${minAge}, ${maxAge}]`);
    }
}

function formatReportHeader(firstName: string, lastName: string, department: string): string {
    return `${firstName} ${lastName} — ${department}`;
}

// The caller calls each function with only the parameters it needs.
validateAge(30, 18, 65);
const reportHeader = formatReportHeader("Ann", "Lee", "Sales");
```
