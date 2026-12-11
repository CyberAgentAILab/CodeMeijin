**Problem:** The failure path and the happy path share a single line, so the reader must evaluate the expression inside-out to find the validation. Each added condition compounds the nesting invisibly — the code stays "flat" for the nesting detector while becoming harder to follow than the nested form it replaced. The assignment-chain form additionally forces tracking a mutable variable across branches when each branch already knows its final answer.

**Solution:** Handle every invalid or special case with a guard clause that returns the default immediately, then let the main logic read straight down. With aggressive early returns no `elif`/`else` is needed and the intermediate variable disappears. A *single* value-mapping ternary with no guard predicate (`return 'A' if score > 80 else 'B'`) is fine — do not convert those.

**Guideline:** [Principle](../principles/function_design.md#use-early-returns-to-reduce-nesting)

## Python

```python
# BEFORE: validation hidden inside expressions; branches feed one variable
def extract_edited_file_path_t16_before(event):
    tool_input = event.get("tool_input", {})
    file_path = tool_input.get("file_path", "") if isinstance(tool_input, dict) else ""
    return file_path if isinstance(file_path, str) else ""


def classify_temperature_t16_before(celsius):
    if celsius < 0:
        label = "freezing"
    elif celsius < 25:
        label = "moderate"
    else:
        label = "hot"
    return label


assert (
    extract_edited_file_path_t16_before({"tool_input": {"file_path": "a.py"}})
    == "a.py"
)
assert extract_edited_file_path_t16_before({"tool_input": "a.py"}) == ""
assert (
    extract_edited_file_path_t16_before({"tool_input": {"file_path": 3}}) == ""
)
assert extract_edited_file_path_t16_before({}) == ""
assert classify_temperature_t16_before(-5) == "freezing"
assert classify_temperature_t16_before(10) == "moderate"
assert classify_temperature_t16_before(30) == "hot"
```

```python
# AFTER: every invalid shape exits at the top; branches return directly
def extract_edited_file_path_t16_after(event):
    tool_input = event.get("tool_input", {})
    if not isinstance(tool_input, dict):
        return ""
    file_path = tool_input.get("file_path", "")
    if not isinstance(file_path, str):
        return ""
    return file_path


def classify_temperature_t16_after(celsius):
    if celsius < 0:
        return "freezing"
    if celsius < 25:
        return "moderate"
    return "hot"


assert (
    extract_edited_file_path_t16_after({"tool_input": {"file_path": "a.py"}})
    == "a.py"
)
assert extract_edited_file_path_t16_after({"tool_input": "a.py"}) == ""
assert (
    extract_edited_file_path_t16_after({"tool_input": {"file_path": 3}}) == ""
)
assert extract_edited_file_path_t16_after({}) == ""
assert classify_temperature_t16_after(-5) == "freezing"
assert classify_temperature_t16_after(10) == "moderate"
assert classify_temperature_t16_after(30) == "hot"
```

## TypeScript

```typescript
// BEFORE: stacked ternary forces inside-out reading
function describeBatteryLevelT16Before(percentage: number): string {
    return percentage === 0 ? "empty" : percentage < 20 ? "low" : "charged";
}
```

```typescript
// AFTER: each condition is decided at the top level and returns immediately
function describeBatteryLevelT16After(percentage: number): string {
    if (percentage === 0) {
        return "empty";
    }
    if (percentage < 20) {
        return "low";
    }
    return "charged";
}
```
