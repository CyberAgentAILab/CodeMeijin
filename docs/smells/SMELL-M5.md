<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-M5: Vague Function Name

**Severity:** MEDIUM — Fix when touching the file.

**Trigger:** A function name uses a generic verb prefix — `process`, `handle`, `do`, `run`, `manage`, `execute`, `perform` — without a qualifier naming the specific operation.

**How to fix:** Rename the function with a verb that names the exact operation it performs.

For example, `split_on_delimiter` or `filter_expired_tokens`. If no single specific verb fits, the function does more than one thing; split it first.

The camelCase forms count too: `processData`, `handleRequest`, `doWork`, and so on.

<!-- not executed: body is an illustrative stub -->
<!-- pytest.mark.skip -->
```python
# VIOLATION: what does this actually do?
def process_string(text: str) -> str:
    ...  # could be split, strip, uppercase, replace — impossible to tell from the name
```

```typescript
// VIOLATION: same problem in TypeScript
function handleData(data: string[]): string[] {
    // sort? filter? transform? deduplicate?
    return data;
}
```

**Why it's harmful:** The name describes a category of activity, not the actual transformation. A reader must open the function body to learn what it does — every time. The name provides zero information that isn't already conveyed by "this is a function."

```python
# FIXED: each name states the exact operation
def split_on_whitespace(text: str) -> list[str]:
    return text.split()

def strip_html_tags(text: str) -> str:
    import re
    return re.sub(r'<[^>]+>', '', text)

def capitalize_first_word(text: str) -> str:
    return (text[0].upper() + text[1:]) if text else text


assert split_on_whitespace("scores are high") == ["scores", "are", "high"]
assert strip_html_tags("<b>hello</b>") == "hello"
assert capitalize_first_word("hello world") == "Hello world"
```

```typescript
// FIXED
interface User { email: string; }
interface LogRecord { createdAt: number; }

function deduplicateByEmail(users: User[]): User[] {
    return [...new Map(users.map((u) => [u.email, u])).values()];
}

function sortByCreatedAtDescending(records: LogRecord[]): LogRecord[] {
    return [...records].sort((a, b) => b.createdAt - a.createdAt);
}
```

**Guideline:** [Principle](../principles/function_design.md#use-descriptive-unabbreviated-names) — examples: [Python](../python/coding/function_design.md#use-descriptive-unabbreviated-names) | [TypeScript](../typescript/coding/function_design.md#use-descriptive-unabbreviated-names)
