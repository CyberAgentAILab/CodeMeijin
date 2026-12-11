**Problem:** The boolean is opaque at the call site — `render_content(text, True)` is meaningless without reading the source. The function bundles two distinct behaviors under one name, violating Single Responsibility.

**Solution:** Create two functions with explicit names that describe each behavior. If code is genuinely shared between both paths, extract it into a private utility and call it from both.

## Python

```python
# BEFORE: render_content(text, True) — caller must read source to know what True means
def render_content_t10_before(content, is_preview):
    if is_preview:
        return f"<preview>{content[:100]}...</preview>"
    else:
        return f"<article>{content}</article>"


assert render_content_t10_before("x" * 150, True) == f"<preview>{'x' * 100}...</preview>"
assert render_content_t10_before("hello", False) == "<article>hello</article>"
```

```python
# AFTER: explicit intentions — render_preview(text) vs render_article(text)
def render_preview(content):
    return f"<preview>{content[:100]}...</preview>"


def render_article(content):
    return f"<article>{content}</article>"


assert render_preview("x" * 150) == f"<preview>{'x' * 100}...</preview>"
assert render_article("hello") == "<article>hello</article>"
```

## TypeScript

```typescript
/// <reference lib="dom" />
// BEFORE: ambiguous usage — setVisibility(id, true) vs setVisibility(id, false)
function setVisibilityT10Before(elementId: string, isVisible: boolean): void {
    const el = document.getElementById(elementId);
    if (!el) return;

    if (isVisible) {
        el.style.display = 'block';
        el.setAttribute('aria-hidden', 'false');
    } else {
        el.style.display = 'none';
        el.setAttribute('aria-hidden', 'true');
    }
}
```

```typescript
/// <reference lib="dom" />
// AFTER: explicit intention — showElement(id) vs hideElement(id)
function showElement(elementId: string): void {
    const el = document.getElementById(elementId);
    if (el) {
        el.style.display = 'block';
        el.setAttribute('aria-hidden', 'false');
    }
}

function hideElement(elementId: string): void {
    const el = document.getElementById(elementId);
    if (el) {
        el.style.display = 'none';
        el.setAttribute('aria-hidden', 'true');
    }
}
```
