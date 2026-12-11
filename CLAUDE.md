# Guidelines for Claude Code

This project contains coding guidelines. When working on this codebase, follow these guidelines:

## Git Workflow

See [Git Guidelines](./docs/git/)

## Coding Standards

- [Python Guidelines](./docs/python/)
- [TypeScript Guidelines](./docs/typescript/)

## Working on This Repository

One of those rules is enforced rather than trusted. `docs/principles/` may not link outside itself, and the `check-principles-links` program in `src/documentation_architecture/` fails the build if it does.

## Quality Assessment

The violation checklist and the function structure rules live in [`.claude/rules/quality-checklist.md`](./.claude/rules/quality-checklist.md). It is a project rule, so Claude Code loads it into every session automatically — there is no need to open it.

Language-specific additions live beside it and load only when a matching file is read: [`.claude/rules/python.md`](./.claude/rules/python.md) for `**/*.py` and [`.claude/rules/typescript.md`](./.claude/rules/typescript.md) for `**/*.{ts,tsx}`.

These same files are what other repositories consume, through the plugin or the deprecated clone setup, so keep them portable: no wording that only makes sense inside this repository, and paths written relative to the rule file.