<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H2: Deep Nesting

**Severity:** HIGH — Fix before merging.

**Trigger:** Control flow is nested `nesting_limit` or more levels deep inside a function, where one level is one fact the reader must hold to know a line runs.

**Threshold:** `rules/python.json` sets `nesting_limit` to 3, and the checker reports it; `rules/typescript.json` sets `nesting_limit` to 3, and a reviewer checks it.

**How to fix:** Turn each error condition into an early return at the top of the function, and name a compound condition with a predicate function. See [T3: Deep Nesting Flattening](../transformations/T3.md).

Extract the guard logic into a dedicated validation function.

See [What counts as a level](#what-counts-as-a-level) below for how the trigger counts the facts a reader must hold.

```python
def handle(request):
    if request:
        if request.is_valid():
            # ← 3 levels: VIOLATION if 3 reaches `nesting_limit`
            if request.has_permission():
                return request.process()


import types
request = types.SimpleNamespace(
    is_valid=lambda: True,
    has_permission=lambda: True,
    process=lambda: 'ok',
)
assert handle(request) == 'ok'
```

**Why it's harmful:** "Arrow code" — deeply indented logic is hard to follow. To read one nested statement you must reconstruct the *conjunction* of every enclosing condition and hold all of them at once: `return request.process()` above runs only when the request exists **and** is valid **and** carries permission. Sequential guard clauses do not accumulate that way — a guard does not enclose what follows it, so the reader drops its condition immediately and never carries it again — which is why the fix is early returns rather than fewer conditions. Error paths also scatter throughout nested `else` branches.

## What counts as a level

**A level is one fact.** A *fact* is a proposition that must be true for the line to run, and a construct contributes however many facts its body is entered under. Facts come only from constructs that **enclose** the line: ask *"under what circumstances does this line run?"* of the innermost statement, and the number of facts in the answer is the depth. The definition this rests on, with its terms and its stated approximations, is [Cognitive Load](../principles/cognitive_load.md).

Composing those answers into the depth of a whole function is the same question applied to every statement, keeping the worst answer. `spec/nesting_depth.py` is that rule written out, and it is normative: it settles any case this page leaves open, and `tests/python_quality_analysis/test_nesting_depth_differential.py` holds the checker to it.

What each construct contributes is one table, [What each construct adds](../principles/cognitive_load.md#what-each-construct-adds), and every row of it is derived by one procedure: write the full answer to "does this line run?" as a conjunction, delete the construct, and see which propositions vanish. A construct whose body always runs — `with`, a `try` body, `finally` — deletes nothing from that conjunction and so charges nothing:

<!-- not executed: illustrates the counting rule, not a runnable unit -->
<!-- pytest.mark.skip -->
```python
def write_report(path, rows):
    with open(path, 'w') as handle:   # +0 — the body always runs
        for row in rows:              # 1  — once per row
            if row.visible:           # 2  — when visible
                handle.write(row.text)
# depth 2 — compliant


def retry_read(path, retry_allowed):
    try:                              # +0 — the body always runs
        return open(path).read()
    except OSError:                   # 1  — only when it failed
        if retry_allowed:             # 2  — and retrying is allowed
            for attempt in range(3):  # 3  — for each attempt
                print(attempt)        # ← VIOLATION
    return ''
```

## One test can carry several facts

A single `if` can push a line over the threshold, because the test splits into one fact per conjunct. It splits at `and` and `or` and nowhere else, and the two split differently — an `and` hands the body every conjunct, an `or` hands it only the disjunction. [An `and` charges more than an `or`](../principles/cognitive_load.md#an-and-charges-more-than-an-or) tabulates the four cases, body and `else` for each connective. In code the difference looks like this:

<!-- not executed: illustrates the counting rule, not a runnable unit -->
<!-- pytest.mark.skip -->
```python
for child in children:                                                    # 1
    if isinstance(child, list) and child and isinstance(child[0], str):  # 4 — ← VIOLATION
        bodies.append(child)

for child in children:                          # 1
    if not isinstance(child, list) or not child:  # 2 — one fact, not two
        continue
    bodies.append(child)
```

The fix for the first loop is to name the condition: `if is_string_headed_list(child):` charges its body 1 instead of 4, because the name stands in for the three propositions.

An `elif` chain accumulates for the same reason: the second branch runs under "the first test failed **and** this one held", and the third adds another negation on top. A nine-branch chain reaches depth 9, and the fix is a dispatch table or a `match`, whose cases each charge 1 against one shared subject.

## Guard clauses are flat, with no exemption needed

A line *after* an `if` is not inside it, so the `if` contributes nothing to that line. Sequential guards therefore stay flat automatically — however many you write, and at any depth. A guard charges only its own body: the statement inside it runs under one fact. That holds whether the `return` carries a value or not — `return` and `return 0` are reached under exactly the same condition, so nothing turns on the difference between them. A worked count over a two-guard function is in [Enclosure](../principles/cognitive_load.md#enclosure).

This is why the fix for deep nesting is early returns. Not because a rule pardons them: because an early return genuinely stops enclosing the rest of the function, while an `else` does not.

## Nested definitions are separate functions

A `def` or `class` inside a function starts its own scope and is measured on its own. Nesting inside it does not add to the enclosing function's depth, and the enclosing function's conditions do not count toward its.

**Guideline:** [Principle](../principles/function_design.md#use-early-returns-to-reduce-nesting) — examples: [Python](../python/coding/function_design.md#use-early-returns-to-reduce-nesting) | [TypeScript](../typescript/coding/function_design.md#use-early-returns-to-reduce-nesting)
