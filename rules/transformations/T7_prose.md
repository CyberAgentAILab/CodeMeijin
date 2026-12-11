**Problem:** A reader must mentally track what a variable means at each line. When the type or semantic purpose changes silently, every use of that name carries ambiguity.

**Solution:** Introduce a new, descriptively named variable for each distinct value. The name should describe what the value *is*, not what computation produced it.

**Guideline:** [Python Function Design](../python/coding/function_design.md#avoid-reassigning-variables-with-exceptions-for-transformation-pipelines)

## Python

```python
# BEFORE: result holds a number, then a float, then a string, then a string
def summarize_t7_before(numbers):
    result = sum(numbers)
    result = result / len(numbers)
    result = f"Avg: {result:.2f}"  # type changed from number to string — VIOLATION
    result = result.upper()        # still string, but meaning shifted — VIOLATION
    return result


assert summarize_t7_before([2, 4, 6]) == "AVG: 4.00"
```

```python
# AFTER: each variable name describes what it holds; no type surprises
def summarize_t7_after(numbers):
    total_sum = sum(numbers)
    average_value = total_sum / len(numbers)
    formatted_average = f"Avg: {average_value:.2f}"
    return formatted_average.upper()


assert summarize_t7_after([2, 4, 6]) == "AVG: 4.00"
```

## TypeScript

```typescript
// BEFORE: result is widened to string | number, type assertions required throughout
function summarizeT7Before(numbers: number[]): string {
    let result: number | string = numbers.reduce((acc, n) => acc + n, 0);
    result = (result as number) / numbers.length;
    result = `Avg: ${(result as number).toFixed(2)}`;  // type changed — VIOLATION
    return (result as string).toUpperCase();
}
```

```typescript
// AFTER: each variable has a precise type and name; no casts needed
function summarizeT7After(numbers: number[]): string {
    const totalSum: number = numbers.reduce((acc, n) => acc + n, 0);
    const averageValue: number = totalSum / numbers.length;
    const formattedAverage: string = `Avg: ${averageValue.toFixed(2)}`;
    return formattedAverage.toUpperCase();
}
```
