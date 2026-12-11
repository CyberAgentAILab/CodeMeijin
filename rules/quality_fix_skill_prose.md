---
name: quality-fix
description: Sweep existing Python code for the guideline violations the checker reports (the <!-- checked-rules-key --> of <!-- python-registry-path -->) and fix them in severity order until the checker is clean. Use when asked to clean up, refactor, or bring a module into compliance with the coding guidelines.
argument-hint: [files or directories]
---

<!-- generated-notice -->

# Quality Fix: detect → lookup → fix → verify

Fix every checker-detectable guideline violation in the given scope, in
severity order, until the checker's report lists none. Consume the checker's JSON
output only — never parse the human-readable tree output.

## Step 1 — Determine the scope

- If arguments were given (`$ARGUMENTS`), the scope is those paths — files,
  directories, or both. Pass them through unchanged: `<!-- check-command -->` walks a
  directory argument for the `*.py` files under it.
- If no arguments were given, the scope is the changed Python files:
  `.py` files that differ from the repository's default branch, including
  uncommitted changes. Collect them with:

  ```bash
  git diff --name-only --diff-filter=ACMR origin/HEAD...HEAD -- '*.py'
  git diff --name-only --diff-filter=ACMR -- '*.py'
  ```

  If `origin/HEAD` does not resolve, use the locally available default
  branch, or ask the user which base to compare. Include untracked Python
  files in the scope.

- If the scope resolves to zero Python files, report that and stop.

- Skip nothing on your own initiative. A repository that keeps deliberate
  violation fixtures, vendored code, or generated files states them as
  `<!-- exclude-flag --> GLOB` on the checker invocation, and the same patterns belong on
  every run of it.

## Step 2 — Detect violations

Run the combined checker over the whole scope in one invocation:

```bash
uv run --no-dev --project <plugin-root> <!-- check-command --> <path> [path ...] <!-- json-format-flag -->
```

(Replace `<plugin-root>` with the directory `<!-- plugin-root -->` relative to this skill
file. Install `uv` if it is unavailable.)

Exit status 0 or <!-- violations-exit --> means stdout is a JSON document whose `<!-- report-key -->`
array holds one record per finding, and an empty array means the scope is
clean. Inspect the array even after exit status 0. Fix records whose
`<!-- field-level -->` is `<!-- level-warn -->` along with the other findings.
Status <!-- rejected-exit --> means the checker rejected an argument or
could not read or parse a file. Read stderr for the cause, address it, then
run the checker again.

## Step 3 — Sort findings by severity

Order the violations by each record's `<!-- field-severity -->`, in the priority order of
[<!-- checklist-path -->](<!-- plugin-root -->/<!-- checklist-path -->).
Within the same severity, keep file order so related fixes in one file happen
together. Fix every finding of one severity before starting the next.

## Step 4 — Look up the fix, then apply it

Before fixing the first finding of a smell ID, read its two pages once:

1. Read the trigger definition on the page of its `<!-- field-smell-id -->`, the file
   `<!-- smell-page -->` in [<!-- smell-directory -->/](<!-- plugin-root -->/<!-- smell-index-path -->),
   to confirm the finding and understand the boundary conditions.
2. Read the transformation entry `<!-- field-fix-ref -->` points at relative to the plugin root and apply that
   transformation — do not improvise a different restructuring.

While fixing, follow the Function Structure Rules in
[<!-- checklist-path -->](<!-- plugin-root -->/<!-- checklist-path -->).

If a finding cannot be fixed without a design decision that belongs to the
user (e.g. SMELL-H1 on a public API whose signature other repositories
depend on), skip it, continue with the rest, and list it in the final report
instead of forcing a fix.

## Step 5 — Re-check until clean

After fixing each file's findings, re-run the Step 2 command over the full
scope. New findings can appear as code moves — treat them as new work items
and repeat Steps 3–4. Loop until the `<!-- report-key -->` array is empty or only skipped
findings remain. If a finding returns after you fixed it twice, stop fixing it and list
it in the final report, with the findings it alternates with.

## Step 6 — Verify behavior is preserved

Once the checker is clean, run the tests for the modules that were touched,
with the repository's own test command. If no test maps to a touched module,
run the full suite. A test failure means a fix changed behavior — repair the
fix (not the test) before finishing.

## Step 7 — Report

Summarize: violations fixed per smell ID, files touched, findings skipped
(with the reason), and the test result. Do not commit — leave the changes in
the working tree for review.
