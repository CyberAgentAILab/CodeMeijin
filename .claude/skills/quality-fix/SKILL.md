---
name: quality-fix
description: Sweep existing Python code for the guideline violations the checker reports (the checked_rules of rules/python.json) and fix them in severity order until the checker is clean. Use when asked to clean up, refactor, or bring a module into compliance with the coding guidelines.
argument-hint: [files or directories]
---

<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

Read and follow the shared [quality-fix workflow](../../../skills/quality-fix/SKILL.md).
Resolve its relative paths from that skill file. The guideline root is the
repository containing that file.
