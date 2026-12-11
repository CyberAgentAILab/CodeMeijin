<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H8: Boolean Control Flag

**Severity:** HIGH — Fix before merging.

**Trigger:** A function takes a boolean argument that selects between two unrelated logic paths with no shared code between the branches.

**How to fix:** Split the function into two functions whose names state each behavior. See [T10: Control Flag Removal](../transformations/T10.md).

```python
def render_content(content, is_preview):  # ← what does True mean at the call site?
    if is_preview:
        return f"<preview>{content[:100]}...</preview>"
    else:
        return f"<article>{content}</article>"


assert render_content("hello", True) == "<preview>hello...</preview>"
assert render_content("hello", False) == "<article>hello</article>"
```

```typescript
declare const db: { forceUpdate(userId: string): void; updateAllowedFields(userId: string): void; };
declare const auditLog: { write(userId: string, role: string): void; };

function updateUser(userId: string, isAdminMode: boolean): void {
    if (isAdminMode) {
        db.forceUpdate(userId);           // distinct logic path A
        auditLog.write(userId, 'admin');
    } else {
        db.updateAllowedFields(userId);   // distinct logic path B
    }
}
```

**Note:** Minor behavioral variations are not violations — `sort(items, reverse=True)` or `format(value, include_sign=False)` are clear and readable. The smell applies when the two branches represent entirely distinct operations with no shared code.

**Why it's harmful:** The boolean is opaque at the call site — `render_content(text, True)` is meaningless without reading the implementation. The function violates Single Responsibility by hiding two behaviors under one name.

<!-- SMELL-H9 is retired: PR #143 proposed it (single-subclass intermediate class) and was closed because SMELL-H5 covers the case. -->
