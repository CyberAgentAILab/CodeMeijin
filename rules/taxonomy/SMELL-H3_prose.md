```python
def summarize(numbers):
    result = sum(numbers)          # result is a number
    result = result / len(numbers) # result is still a number (OK so far)
    result = f"Avg: {result:.2f}"  # result is now a string  ← VIOLATION
    result = result.upper()        # result is a formatted string ← VIOLATION
    return result


assert summarize([2, 4]) == "AVG: 3.00"
```

**Why it's harmful:** Readers must track what `result` means at each point. The variable's type and semantic purpose change silently, increasing cognitive load.

**Note:** Reassignment is acceptable when the variable always represents the same concept in a different state (transformation pipeline pattern). See [Python Function Design](../python/coding/function_design.md#avoid-reassigning-variables-with-exceptions-for-transformation-pipelines).

```python
def summarize(numbers):
    total_sum = sum(numbers)
    average_value = total_sum / len(numbers)
    formatted_average = f"Avg: {average_value:.2f}"
    uppercase_summary = formatted_average.upper()
    return uppercase_summary


assert summarize([2, 4]) == "AVG: 3.00"
```
