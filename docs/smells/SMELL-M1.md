<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-M1: Abbreviated Names

**Severity:** MEDIUM — Fix when touching the file.

**Trigger:** A variable or a function uses an abbreviation or a single letter instead of a full descriptive name, outside a binding whose every use fits inside one expression.

**How to fix:** Use a full descriptive name that states the purpose of the value.

For example: `scores_dataframe`, `result_indices`, `average_score`.

```python
# Python — VIOLATION
def proc_data(df, ax):
    avg = sum(df) / len(df)
    for i, val in enumerate(df):
        if val > avg:
            ax.append(i)
    return ax


assert proc_data([1, 2, 3, 10], []) == [3]
```

```typescript
// TypeScript — VIOLATION
function procData(df: number[], ax: number[]): number[] {
    const avg = df.reduce((s, v) => s + v, 0) / df.length;
    df.forEach((val, i) => { if (val > avg) ax.push(i); });
    return ax;
}
```

**Forbidden abbreviations (Python):** `df`, `ax`, `cv`, `i`, `j`, `img`, `f`, `e`, `calc_val()`

**Forbidden abbreviations (TypeScript):** `btn`, `img`, `elem`, `arr`, `obj`, `fn`, `val`, `ctx`, `cfg`

**Why it's harmful:** Every abbreviation requires readers to mentally decode the intended meaning. Decoding accumulates with each variable.

**Exception — single-expression scope:** A short or single-letter name is allowed when the variable's binding and *every* use fit inside one expression — a comprehension, generator expression, or lambda (Python), or an expression-bodied arrow (TypeScript). The source is co-located, so the contents are self-evident. Within that expression the name's form is not judged — even an abbreviation from the forbidden lists above is acceptable there; those lists apply to statement-level bindings only (regular variables, statement-bodied-function parameters, loop targets), not to a lambda or expression-bodied-arrow parameter.

```python
values = [1, 2, 3, 4]
words = ["ok", "fine", "hi"]

# NOT a violation — each short name is bound and used within a single expression
squares = [v * v for v in values]
total = sum(n * n for n in values)
longest = max(words, key=lambda w: len(w))

assert squares == [1, 4, 9, 16]
assert total == 30
assert longest == "fine"

# VIOLATION — a statement-level loop; `v` should be a descriptive name like `value`
running_total = 0
for v in values:
    running_total += v
assert running_total == 10
```

```typescript
// NOT a violation — the parameter is bound and used within one expression
const squares = values.map(v => v * v);

// VIOLATION — a block-bodied arrow is a statement block, not a single expression;
// the parameter must stay descriptive (`user`, not `u`)
const names = users.map(user => {
    const trimmed = user.name.trim();
    return trimmed.toUpperCase();
});
```

The exception does not extend to statement-level `for` loops, block-bodied arrow functions, or any variable read across multiple statements — those require full descriptive names.

**Guideline:** [Principle](../principles/function_design.md#use-descriptive-unabbreviated-names) — examples: [Python](../python/coding/function_design.md#use-descriptive-unabbreviated-names) | [TypeScript](../typescript/coding/function_design.md#use-descriptive-unabbreviated-names)
