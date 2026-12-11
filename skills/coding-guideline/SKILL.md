---
name: coding-guideline
description: Apply the CodeMeijin guidelines when writing, refactoring, or reviewing Python or TypeScript code. Consult the applicable checklist and smell definitions before fixing violations.
---

<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# Coding guidelines

The plugin root is the directory `../..` relative to this skill.
Coding guidelines: apply these rules when writing or reviewing code. For a matching rule, read docs/smells/SMELL-<ID>.md inside the plugin before fixing it. Read .claude/rules/quality-checklist.md inside the plugin for function structure rules.

Read [python.md](../../.claude/rules/python.md) or [typescript.md](../../.claude/rules/typescript.md) for the rules of the file's language. Resolve links in
those files relative to the files themselves, inside the plugin root.

For a Python quality sweep, use the `quality-fix` skill. The checker detects
only the rules listed in [rules/python.json](../../rules/python.json) under
`checked_rules`; review the remaining rules yourself.
When no hook checks your edits, run the Step 2 command of
the `quality-fix` skill on each Python file you changed, and fix what it
reports.
