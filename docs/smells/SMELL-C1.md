<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-C1: Oversized Function

**Severity:** CRITICAL — Never commit; fix immediately.

**Trigger:** A function body holds more than `statement_limit` statements.

**Threshold:** `rules/python.json` sets `statement_limit` to 10, and the checker reports it; `rules/typescript.json` sets `statement_limit` to 10, and a reviewer checks it.

**How to fix:** Split the function by phase, so each responsibility is a function of its own. See [T1: Long Function Decomposition](../transformations/T1.md).

Typical phases are filter, transform, format and save, and each becomes a named helper function.

[What Counts as One Statement](../typescript/coding/function_design.md#what-counts-as-one-statement) states the TypeScript count. The rest of this section states the Python rule.

In Python, prose costs nothing — a docstring, a bare string literal, a comment — and a nested `def` or `class` costs one for its name rather than the statements in its body. Nothing else needs a rule: the signature line, decorators, closing delimiters, and blank lines are not statements, so they are absent from the count rather than exempted from it. See [What Counts as One Step](../principles/function_design.md#what-counts-as-one-step) for the authoritative rule.

<!-- not executed: body is an illustrative stub -->
<!-- pytest.mark.skip -->
```python
def process_and_report(data, config, output_path):
    ...  # many statements: filtering, transforming, formatting mixed together
    # ← VIOLATION: exceeds `statement_limit`
```

**Reformatting is free.** The count is per statement, not per physical line, so it is
**invariant under reformatting**: a `raise ValueError(...)` split over three lines, or a
call written one argument per line, costs exactly what the same code costs written flat.
A formatter can never push a function over the limit, and hand-packing lines can never
bring one under it. The law is executable, as
`test_wrapping_one_call_across_lines_costs_what_writing_it_flat_costs` in
`tests/python_quality_analysis/test_statement_count_properties.py`.

`spec/statement_count.py` is the rule written out, and it is normative: it settles any
case this page leaves open, and
`tests/python_quality_analysis/test_statement_count_differential.py` holds the checker to
it.

**Where this diverges from SMELL-H2.** Both smells count over the same syntax, so a
reader expects them to agree. They answer different questions — [SMELL-H2](SMELL-H2.md)
asks what is carried *into* a block, this asks how many steps precede a line — and two
shapes show it:

- **A test's conjuncts.** `if first and second and third:` charges its body 3 levels for
  SMELL-H2 and 1 statement here. All three propositions are available inside the block,
  but the conjunction is consumed by the statement it gates.
- **A `match` case.** SMELL-H2 charges a level per case, because entering one means the
  subject matched that pattern. Here a `case` header charges nothing: it opens a clause
  of the `match`, the same as `else`, `except`, and `finally`. A twelve-case dispatch
  costs its case bodies plus one for the `match`.

An `elif` is where the two **agree**, for the same reason on both sides — Python gives it
a nested `ast.If` node, so SMELL-H2 charges the earlier negations and this charges the
extra statement.

**Why it's harmful:** Long functions force readers to hold the entire function in memory. Individual operations cannot be tested or reused in isolation.

**Guideline:** [Principle](../principles/function_design.md#keep-functions-and-classes-small) — examples: [Python](../python/coding/function_design.md#keep-functions-and-classes-small) | [TypeScript](../typescript/coding/function_design.md#keep-functions-and-classes-small)
