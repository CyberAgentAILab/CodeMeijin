# Quality Assessment

Evaluate code using this framework whenever writing or reviewing code. Fix violations in priority order before moving to lower-severity issues.

**Path note:** links below are relative to this file inside the guideline repository. When this checklist is imported from another repository, the guideline root is `coding_guideline/`.

A name in a code span inside a rule, such as `statement_limit`, is a threshold each language sets. The language documents beside this file state each language's number.

<!-- registry -->

## Function Structure Rules

Every function must be one of two kinds:

- **Utility** — transforms data; uses only stdlib/built-ins; independently testable without other project functions
- **Orchestrator** — composes utilities; exposes data flow via named intermediate variables; calls utilities directly (≤2 levels deep)

```
Allowed:   orchestrator() → utility_a(), utility_b(), utility_c()
Allowed:   utility_a() → stdlib or language built-ins
Forbidden: A() → B() → C() → actual_work()   ← pure delegation, no value added
```

**Orchestrator pattern (target for all production code):**

```python
# utilities.py — each function independently useful and testable
def filter_active(items):
    return [item for item in items if item.is_active]

def transform_format(items):
    return [{'id': item.id, 'name': item.name} for item in items]

def calculate_metrics(items):
    return {'count': len(items), 'total': sum(item.value for item in items)}

# orchestrator.py — data flow visible without jumping to other files
def summarize_active_items(items):
    active_items = filter_active(items)
    formatted_items = transform_format(active_items)
    metrics = calculate_metrics(formatted_items)
    return metrics
```

## Reference Documents

Open these only when the checklist above is not enough — they are large.

| Document | When to consult |
|----------|-----------------|
| [Cognitive Load](../../docs/principles/cognitive_load.md) | A disputed count, or a C1/H1/H2 verdict that looks wrong: the definition the three thresholds are derived from, its per-construct table, and its stated approximations |
| [Specification SSoT](../../docs/principles/specification_ssot.md) | Choosing an implementation-independent, executable spec form (decision table / property / contract / metamorphic / reference model / type) and its file format; triggered by H12/H13 |
| [Smell Taxonomy](../../docs/smells/README.md) | Detailed triggers, code examples, and rationale for each smell ID above |
| [Transformations](../../docs/transformations/README.md) | Before/after code examples for each fix, one page per transformation |
| [Shared Principles](../../docs/principles/README.md) | The reasoning behind the checklist |
