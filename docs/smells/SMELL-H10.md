<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H10: Guard Logic as Expression

**Severity:** HIGH — Fix before merging.

**Trigger:** Guard or validation logic is written as an expression instead of as early returns: a ternary with a guard predicate and a constant fallback, a branch chain that only assigns one variable and returns it, or a ternary nested in another ternary.

**How to fix:** Convert each guard into an early return, and return directly from each branch. See [T16: Guard Expression to Early Returns](../transformations/T16.md).

Each guard clause returns the default immediately.

Three flat forms — each keeps the validation shallow enough that deep nesting is not what flags it:

1. **Validation fallback ternary** — a conditional expression whose test is a guard predicate (`isinstance(...)`, `... is None` / `is not None`, or truthiness of the value expression itself) and where exactly one branch is a constant/default (a literal, an empty literal, or an `ALL_CAPS` constant name).
2. **Single-variable assignment chain** — an `if/elif/else` chain (terminal `else` required) whose branches each contain only an assignment to the same variable, immediately followed by `return` of that variable.
3. **Stacked ternary** — a conditional expression nested inside another conditional expression's branch.

```python
def extract_edited_file_path(event: dict[str, object]) -> str:
    tool_input = event.get("tool_input", {})
    # 1. validation hidden inside expressions — VIOLATION (×2)
    file_path = tool_input.get("file_path", "") if isinstance(tool_input, dict) else ""
    return file_path if isinstance(file_path, str) else ""


def describe_payment_status(is_paid: bool, is_overdue: bool) -> str:
    # 2. every branch only feeds `value` — VIOLATION
    if is_paid:
        value = "paid"
    elif is_overdue:
        value = "overdue"
    else:
        value = "pending"
    return value


def describe_battery_level(percentage: int) -> str:
    # 3. ternary inside a ternary — VIOLATION
    return "empty" if percentage == 0 else ("low" if percentage < 20 else "charged")


edit_event: dict[str, object] = {"tool_input": {"file_path": "notes.md"}}
assert extract_edited_file_path(edit_event) == "notes.md"
assert extract_edited_file_path({"tool_input": {"file_path": 42}}) == ""
assert extract_edited_file_path({"tool_input": None}) == ""

assert describe_payment_status(is_paid=True, is_overdue=False) == "paid"
assert describe_payment_status(is_paid=True, is_overdue=True) == "paid"
assert describe_payment_status(is_paid=False, is_overdue=True) == "overdue"
assert describe_payment_status(is_paid=False, is_overdue=False) == "pending"

assert describe_battery_level(0) == "empty"
assert describe_battery_level(19) == "low"
assert describe_battery_level(20) == "charged"
```

**Not a violation:** a single value-mapping ternary with no guard predicate — `return 'A' if score > 80 else 'B'` maps both outcomes to values (selection, not validation) and is endorsed by the guidelines.

**Why it's harmful:** Validation squeezed into an expression hides the guard from the reader: the failure path and the happy path share one line, and every added condition compounds inside-out reading. The assignment-chain form forces tracking a mutable variable across branches when each branch already knows its answer.

**Guideline:** [Principle](../principles/function_design.md#use-early-returns-to-reduce-nesting) — examples: [Python](../python/coding/function_design.md#use-early-returns-to-reduce-nesting) | [TypeScript](../typescript/coding/function_design.md#use-early-returns-to-reduce-nesting)
