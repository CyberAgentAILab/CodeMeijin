---
name: coding-guideline
description: Apply the CodeMeijin guidelines when writing, refactoring, or reviewing Python or TypeScript code. Consult the applicable checklist and smell definitions before fixing violations.
---

<!-- generated-notice -->

# Coding guidelines

The plugin root is the directory `<!-- plugin-root -->` relative to this skill.
<!-- plugin-instruction -->

Read <!-- registry --> for the rules of the file's language. Resolve links in
those files relative to the files themselves, inside the plugin root.

For a Python quality sweep, use the `<!-- quality-fix-skill-name -->` skill. The checker detects
only the rules listed in [<!-- python-registry-path -->](<!-- plugin-root -->/<!-- python-registry-path -->) under
`<!-- checked-rules-key -->`; review the remaining rules yourself.
When no hook checks your edits, run the Step 2 command of
the `<!-- quality-fix-skill-name -->` skill on each Python file you changed, and fix what it
reports.
