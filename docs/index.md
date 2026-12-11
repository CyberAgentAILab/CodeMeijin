<!--pytest-codeblocks:skipfile-->

> **"We write software for someone."**
>
> Software only has value when it serves people. Good engineering practices,
> clean code, and thoughtful design all point toward one goal: better outcomes
> for the people who use what we build. This guideline is our shared commitment
> to that goal.

# Coding Guidelines

Coding guidelines for Python and TypeScript, focused on **readability** and **maintainability**.

## Getting Started

### 1. Install the plugin

The guideline ships as a plugin for Claude Code and Codex. The plugin includes the rules, skills, and hooks, so you can install it directly without adding a copy to your project.

=== "Claude Code"

    Add this repository as a marketplace, then install the plugin from it:

    ```text
    /plugin marketplace add CyberAgentAILab/CodeMeijin
    /plugin install codemeijin@codemeijin --scope local
    ```

    The scope decides who gets the plugin:

    | Scope | Who gets the plugin |
    |----|----|
    | `--scope local` | You, in this repository only. Start here. |
    | `--scope project` | Everyone who works in this repository, once each of them has run the same install command. Use it when the team adopts the guideline together. |
    | `--scope user` | You, in every repository. |

    Always write the scope, because the shell command `claude plugin install` chooses one when you leave it out. [Choose an install scope](https://code.claude.com/docs/en/plugins/install#choose-an-install-scope) in the Claude Code documentation explains where each scope records the plugin.

    Then turn on auto-update for this marketplace, so that you receive new releases. [Turn auto-update on or off for a marketplace](https://code.claude.com/docs/en/plugins/install#turn-auto-update-on-or-off-for-a-marketplace) shows the steps.

    In each new session, Claude Code then:

    - reads a short checklist of every rule at session start;
    - checks each Python file it edits, when [`uv`](https://docs.astral.sh/uv/) is installed, and reports violations back to Claude;
    - offers the `coding-guideline` skill for writing and reviewing code, and the `/quality-fix` skill for a Python quality sweep.

=== "Codex"

    Add this repository as a marketplace, then install the same plugin:

    ```bash
    codex plugin marketplace add CyberAgentAILab/CodeMeijin
    codex plugin add codemeijin@codemeijin
    ```

    Codex can select the `coding-guideline` skill for matching coding tasks without being asked, but selection is not guaranteed. The skill directs Codex to read the rules and run the checker on changed Python files. The checker needs [`uv`](https://docs.astral.sh/uv/). For a Python quality sweep, use the `quality-fix` skill.

    In the Codex CLI, open `/hooks`. Review and trust the following hooks from the plugin.

    <!-- codex-hook-trust-list:start -->

    - `SessionStart` (`codex-session-start.sh`) — Supplies the checklist, even if `uv` is unavailable.
    - `PostToolUse` (`codex-check-quality.sh`) — Checks Python files edited with `apply_patch` when `uv` is installed.

    <!-- codex-hook-trust-list:end -->

    For edits made through other tools, the session instructions direct Codex to run the checker before finishing.

    Hook availability depends on the execution environment and policy. See [Codex hooks](https://learn.chatgpt.com/docs/hooks).

!!! note "Already using the clone or submodule setup?"
    Keep it for now, and do not install the plugin as well: both register the Python quality hook, so every edit would be checked twice. Steps to move from that setup to the plugin will follow here.

### 2. Start Using

Choose your language and development practices:

- **[Shared Principles](principles/README.md)** - Language-agnostic clean-code rules (the single source of truth) referenced by both language guides
- **[Python Guidelines](python/README.md)** - Type safety, testing, project structure
- **[TypeScript Guidelines](typescript/README.md)** - Modern patterns, tooling, best practices
- **[Git Guidelines](git/README.md)** - Commit conventions, branching workflows, automation

### What the plugin promises across releases

A release that changes one of these is a breaking release:

- the plugin name `codemeijin` and the marketplace name `codemeijin`;
- the meaning of each smell ID, such as [`SMELL-C1`](smells/SMELL-C1.md), and each transformation ID, such as [`T1`](transformations/T1.md).

Everything else inside the plugin is internal and can change in any release: the paths of its files and the wording it gives the agent.

## Deprecated: the clone or submodule setup

!!! warning "Deprecated"
    This setup still works, and the paths it references stay in place through the 10.x releases. New installations use the [plugin](#1-install-the-plugin).

### Add the guidelines to your project

From your repository root, add this guideline to a `coding_guideline/` directory. Choose whichever method fits your workflow:

=== "Git Clone"

    Simplest to set up, and easy to keep up to date.

    ```bash
    cd /path/to/your/repository/root
    git clone git@github.com:CyberAgentAILab/CodeMeijin.git coding_guideline
    echo "coding_guideline/" >> .gitignore
    ```

    Update anytime with:

    ```bash
    git -C coding_guideline pull
    ```

=== "Git Submodule"

    Pins the guidelines to a specific commit recorded in your repository—prefer this when reproducibility matters.

    ```bash
    cd /path/to/your/repository/root
    git submodule add git@github.com:CyberAgentAILab/CodeMeijin.git coding_guideline
    git submodule update --init --recursive
    ```

### Configure Claude Code

Append the following to your `CLAUDE.md` file (create it if it doesn't exist):

```markdown
## Coding guidelines

If `coding_guideline/` is missing or empty, restore it before relying on the rules below:

- Added via clone: `git clone git@github.com:CyberAgentAILab/CodeMeijin.git coding_guideline`
- Added via submodule: `git submodule update --init --recursive`

@coding_guideline/.claude/rules/quality-checklist.md

**When creating git commits or pull requests:**
- Read [Git Guidelines](./coding_guideline/docs/git/README.md)

**When asked to handle Copilot review comments on a pull request:**
- Read and follow [copilot-review](./coding_guideline/.claude/skills/copilot-review/SKILL.md)

**When asked to fix coding-guideline violations in existing code:**
- Read and follow [quality-fix](./coding_guideline/.claude/skills/quality-fix/SKILL.md)

These guidelines take precedence over default coding practices.
```

The `@` line is an [import](https://code.claude.com/docs/en/memory#import-additional-files): Claude Code expands the referenced file into context at the start of every session. So the violation checklist — every trigger and its fix — is in front of Claude from the first message, and `git -C coding_guideline pull` is the only thing needed to pick up later changes. You never edit this snippet again.

The restore instructions above the import are deliberately written out rather than linked: if `coding_guideline/` is absent, the import resolves to nothing **silently**, with no error, so Claude needs a literal instruction to recover the directory.

!!! note "Why the skills are invoked by description"
    Claude Code only auto-discovers skills under your repository's own `.claude/skills/` directory, so the skills bundled in `coding_guideline/` are not registered as slash commands. The lines above make them work through natural-language requests instead: ask Claude to "handle the Copilot review comments on PR #123" or "fix the guideline violations in this module", and it reads and follows the corresponding `SKILL.md`. The optional step below registers them properly.

### Optional: scope the language rules and check edits automatically

The import in the `CLAUDE.md` snippet loads on every session, which is why it carries only the compact checklist. The language-specific rules are separate files that load **only when Claude reads a matching source file** — Python rules for `**/*.py`, TypeScript rules for `**/*.{ts,tsx}`. Getting that scoping requires them to sit in your own `.claude/rules/`, which a symlink achieves without copying anything:

```bash
mkdir -p .claude/rules .claude/skills
ln -s ../../coding_guideline/.claude/rules .claude/rules/coding-guideline
ln -s ../../coding_guideline/.claude/skills/quality-fix .claude/skills/quality-fix
ln -s ../../coding_guideline/.claude/skills/copilot-review .claude/skills/copilot-review
```

The rules link covers the whole directory, so a rule file we add or rename later reaches you through `git -C coding_guideline pull` alone. A language you don't use costs nothing, since each language rule stays out of context until Claude reads a file matching its glob. The skill links register `/quality-fix` and `/copilot-review` as real slash commands.

Your repository receives the rule set in two forms:

- **Markdown rules for Claude Code** arrive through the symlink: `.claude/rules/coding-guideline/` points into the checkout.
- **The machine-readable rule set**, `coding_guideline/rules/*.json`, arrives with the checkout itself.
    - The `check-quality` checker needs no checkout. Its package carries its own copy of `rules/*.json`, so the `uvx --from git+...` command in the [tool manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md) runs in any directory.

Two caveats. A symlink whose target is missing is ignored without any warning, so if `coding_guideline/` is gitignored, teammates who have not cloned it yet lose these rules silently — the literal restore instructions in the `CLAUDE.md` snippet are what catch that. And creating symlinks on Windows requires Developer Mode or an elevated shell; without it, skip this step and rely on the `CLAUDE.md` snippet alone.

To have Claude check each Python file it edits against the checklist as soon as it saves, register the `PostToolUse` hook described in the [tool manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md#automatic-checks-in-claude-code-posttooluse-hook). It needs [`uv`](https://docs.astral.sh/uv/) on each developer's machine.

## Philosophy

Asset code is code that multiple stakeholders can understand, trust, and reuse. These guidelines are built around that definition.

📖 **[Read the full philosophy](philosophy.md)**

## Objective

[Goal](principles/goal.md) states the goal every rule derives from.
