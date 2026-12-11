<!--pytest-codeblocks:skipfile-->
# Quality-Analysis Example Fixtures

Runnable Python samples for the `python_quality_analysis` checker. Every
rule `rules/python.json` lists in `required_rules` has minimal
violation/compliant file pairs, and that file's `examples` names each one.
The directory serves two purposes:

1. **Learning the rules** — read a pair to see one rule broken and
   followed, and run `check-quality` against it to compare the output with
   the code and its docstring.
2. **Regression testing** — `tests/python_quality_analysis/test_example_fixtures.py`
   asserts one verdict for every file, decided by `checked_rules` in
   `rules/python.json`:
   - A rule the checker covers: its violation file is reported with exactly
     that rule's ID, and its compliant file with nothing.
   - A rule a reviewer checks: neither file is reported at all. An example
     that tripped a detector would teach the reader a rule other than its own.

`SMELL-M3` governs TypeScript only. Python does not adopt it, so it has no
directory here.

> **Warning:** the `violation_*.py` files break the coding guidelines *on
> purpose*. Never copy them as templates, and do not "fix" them — their
> violations are pinned by the regression tests.

## Layout and naming convention

```
examples/quality-analysis/
  smell_<id>_<name>/          one directory per smell ID
    violation_<variant>.py    breaks exactly that rule, and no other
    compliant_<variant>.py    the refactored counterpart; zero violations
```

Each violation file isolates one trigger variant (e.g. nested loops
separated by a `try`, a wide signature hidden behind `self`), and each
compliant file applies the transformation the guidelines prescribe for it.
The module docstrings say which
[Transformations](../../docs/transformations/README.md)
entry was applied.

The `examples` field of `rules/python.json` names every fixture file and
the smell it belongs to. Which smells the checker reports and which a
reviewer judges is the "Checked by" column of the
[Python rules](../../.claude/rules/python.md).

## Running the checker

Run `check-quality` on one fixture directory or the entire corpus. Use a
shell glob to select only the compliant files. See the
[checker manual](../../src/python_quality_analysis/README.md) for path options.

```bash
# One smell directory
uv run check-quality examples/quality-analysis/smell_c1_oversized_function

# The whole corpus
uv run check-quality examples/quality-analysis

# Only the compliant files (exits 0)
uv run check-quality examples/quality-analysis/*/compliant_*.py
```

From a repository that adopts these guidelines without installing anything:

```bash
uvx --from git+https://github.com/CyberAgentAILab/CodeMeijin@<release-tag> \
  check-quality <file.py>
```

## Understanding the output

See the [checker manual](../../src/python_quality_analysis/README.md) for
exit statuses and how rule levels affect the report. A warning-only report
still contains findings for the reader to fix.

**Text format** (default) — one block per violation:

```text
[SMELL-H2] HIGH error  examples/quality-analysis/smell_h2_deep_nesting/violation_nested_if.py:11  classify_shipping_cost
    nesting depth 3 (threshold: 3)
    fix: docs/transformations/T3.md
```

Reading order: smell ID, severity and the level of the rule, then
`file:line` and the offending function, then a one-line diagnosis, then a
pointer to the transformation that fixes it. A clean run prints `No violations found.`

**JSON format** (`--format json`) — for automated consumers:

```json
{
  "violations": [
    {
      "smell_id": "SMELL-H2",
      "severity": "HIGH",
      "file": "examples/quality-analysis/smell_h2_deep_nesting/violation_nested_if.py",
      "function": "classify_shipping_cost",
      "line": 11,
      "detail": "nesting depth 3 (threshold: 3)",
      "fix_ref": "docs/transformations/T3.md",
      "level": "error"
    }
  ]
}
```

| Field | Meaning |
|-------|---------|
| `smell_id` | Violation ID from the [Smell Taxonomy](../../docs/smells/README.md) |
| `severity` | How urgently the guideline calls for a fix |
| `level` | How the configured rule affects the checker verdict |
| `file` / `line` / `function` | Where the violation lives |
| `detail` | Measured value vs. threshold, or the traced call chain |
| `fix_ref` | Path of the [transformation](../../docs/transformations/README.md) page with before/after examples |

Thresholds: a smell with a threshold reads it from the `parameters` in
`rules/python.json`, and a language file passed with `--config` replaces
it. The fixtures target the values in `rules/python.json`.

## What the edge-case variants pin down

Some variants exist specifically to freeze non-obvious detector semantics:

- `compliant_wrapped_call` (C1) — the longer file of its pair on the page
  and the smaller one in the count: a call a formatter split across several
  lines is one statement, so wrapping registers nowhere in the rule.
- `violation_match_dispatch` (C1) — a `case` header opens a clause of the
  `match` rather than a step of its own, the same as `else`, `except`, and
  `finally`, so a dispatch costs one for the `match` plus its case bodies.
- `compliant_match_dispatch` (C1) — an alternation pattern (`"a" | "b"`)
  serves a whole family from one case body, so naming ten signals across
  four cases costs the same as naming one.
- `violation_elif_branch` (C1) — an `elif` is an `if` inside an `else`, and
  Python gives it a nested `ast.If` node, so each test costs a statement
  where the bare `else` costs none. Two tests is the most the pair can hold:
  one more crosses SMELL-H2's threshold, and the file would report two smells.
- `violation_nested_definition` (C1) — a nested `def` costs its host one step
  whatever it contains, because the name discharges the body; the body is
  measured on its own, and it is the nested function the report names.
- `violation_settings_item_write` (C3) — item assignment into a member
  dict counts as mutation even though the member itself is never
  reassigned.
- `violation_history_append` (C3) — a mutating method call
  (`.append()`) counts; no assignment statement is required.
- `violation_bare_call_delegator` (C4) — a body of one bare call (no
  `return`) is still pure delegation.
- `violation_method_with_self` (H1) — `self`/`cls` is excluded, the rest
  of the signature still counts.
- `compliant_for_if_if` (H2) — a guard does not enclose the statements after
  it, so replacing a nested `if` with one leaves the following lines flat.
- `compliant_with_statement` (H2) — `with` adds no level: nothing decides
  whether its body runs. Counting it would report this file at depth 3.
- `violation_except_handler` (H2) — an `except` handler does add one, because
  it runs only when that exception was raised; the `try` body does not.
- `violation_match_case` (H2) — each `case` charges one level against one
  shared subject however many cases there are, and nesting inside a case
  counts from there. Unlike an `elif` chain, the cases accumulate no
  negations.
- `violation_elif_chain` (H2) — an `elif` is an `else` holding an `if`, so
  each branch adds every earlier test's negation plus its own; three
  branches reach depth 3 with nothing nested inside them.
- `compliant_elif_chain` (H2) — the branches tested one value against
  constants, so a mapping replaces them and nothing encloses the result.
- `violation_compound_condition` (H2) — every conjunct of an `and` is
  available to the body, so a three-conjunct test is depth 3 on its own.
- `compliant_compound_condition` (H2) — a named predicate
  [discharges](../../docs/principles/cognitive_load.md#discharge-why-extraction-is-always-the-fix)
  the conjunction to one fact, and the predicate itself is depth 0 because a
  `return` consumes its condition instead of holding it. Its second
  function pins the half most often misread: an `or` charges **one**,
  because short-circuiting hides which side fired.
- `compliant_stacked_ternary` (H10) — a *single* value-mapping ternary with
  no guard predicate (`'A' if score > 80 else 'B'`) is endorsed and never
  reported.
- `violation_assignment_chain` (H10) — an `if/elif/else` chain counts only
  when every branch assigns the same single variable, the chain has a
  terminal `else`, and the variable is returned immediately afterwards.
- `compliant_bare_dict_annotation` (H11) — a homogeneous mapping
  annotation (`dict[str, int]`) is endorsed and never reported; only
  `dict`, `dict[str, object]`, and `dict[str, Any]` fire.
- `violation_heterogeneous_literal_build` (H11) — with no return
  annotation, a returned literal whose keys are all hard-coded strings
  and whose values mix syntactic types counts as a schema; a function
  annotated with anything other than a weak dict is trusted and never
  reported on its literals.
