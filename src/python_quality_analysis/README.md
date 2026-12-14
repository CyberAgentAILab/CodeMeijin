# Python Quality Analysis Tools

<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

The `python_quality_analysis` package (under `src/`) provides CLI tools that automate detection of several violations in Python codebases. Within this repository, run them through `uv run`:

| Tool | Detects | Usage |
|------|---------|-------|
| `check-quality` | Every rule the checker reports, in one run | `uv run check-quality <path> [path ...]` |
| `analyze-call-graph` | The rules found by walking the call graph: delegation chains, parameter counts, nesting and guard expressions | `uv run analyze-call-graph <file.py>` |
| `count-statements` | Oversized functions only | `uv run count-statements <file.py> [file2.py ...]` |

`checked_rules` in `rules/python.json` declares which rules have detectors. The "Checked by" column of `.claude/rules/python.md` shows them beside each rule.

`check-quality` takes files and directories. A directory argument is walked
for `*.py` files, so one path covers a whole package:

```bash
uv run check-quality src tests
```

`--exclude GLOB` skips paths, and the flag repeats:

```bash
uv run check-quality . --exclude 'examples/**' --exclude 'spec/**'
```

A pattern is matched whole against each path relative to the project root, and
against the directories above it — `**` spans any number of directories, and a
pattern that names a directory skips everything under it, so `examples` and
`examples/**` both skip a file inside `examples/`. This is the shape `flake8`
and `mypy` give their own `exclude` settings, and the same patterns work for a
manual run, for a CI job, and for the PostToolUse hook below.

Exclusion is judged on the report's own paths, not only on the input list, so a
file that no argument names still goes unreported when a pattern covers it. That
matters because the call-graph detectors follow imports out of the
files handed to them: without it, excluding a directory would still report the
violations an included file reaches inside it.

Every rule threshold these commands enforce is a parameter of the rule registry. `rules/python.json` states each one in the `parameters` of the smell it belongs to, so no number is written in the analyzer code. A project that wants its own limits copies `rules/python.json`, edits its `parameters`, and passes the copy:

```bash
uv run check-quality <file.py> --config config/python-rules.json
```

The file `--config` names replaces `rules/python.json` whole, so each threshold has exactly one source. The file is checked against the rule registry before the run starts, and a file that breaks the registry's schema stops the run with exit status 2. No flag states a threshold.

A copy may state the guideline release it is written for in `guideline_version`, as `rules/python.json` does. The checker compares that value with its own version by exact match, because a rule ID can mean something else in another release. A different version stops the run with exit status 2 and names both versions:

```text
error: config/python-rules.json is written for guideline 10.1.0, and this checker is 10.2.0.
       Run the checker at v10.1.0, or update the file to 10.2.0.
```

The comparison runs before the schema check. A file written for another release can break the current schema, for example by naming a retired rule ID, and it still gets this message rather than the schema error.

A copy without `guideline_version` is read without this comparison.

See [Rule levels](#rule-levels) to configure which violations are reported
and which fail the run.

How far the call graph reaches is a budget, not a rule: `max_depth` in `analysis_budgets.json`, which ships with the package. `--budgets` names a file that replaces it, in the same shape:

```json
{
  "max_depth": 8
}
```

`max_depth` has exactly one source as well, so `--max-depth` stops the run with exit status 2.

Runnable violation/compliant sample pairs for every detectable smell live in [`examples/quality-analysis/`](../../examples/quality-analysis/README.md) — point `check-quality` at them to see each detector fire, and stay silent on the refactored counterparts.

All three tools accept `--format json` for machine-readable output. The report's `violations` array holds one record per finding. Each record holds the fields `smell_id`, `severity`, `file`, `function`, `line`, `detail` and `fix_ref`. A record of `check-quality` also holds `level`, the level of the rule it breaks. The `fix_ref` field names the page of the matching [transformation](../../docs/transformations/README.md), so automated consumers such as a Claude Code hook can jump straight to the fix guidance.

`count-statements` exits with status 1 when it reports a violation. `analyze-call-graph` exits with status 1 when it reports a CRITICAL or HIGH violation, and when it finds no function from the entry point.

`check-quality` parses every file it is given before it analyzes any. If a file cannot be read or parsed as UTF-8 Python, the checker names the file and exits with status 2 before producing a report.

Other repositories can run the combined checker without installing anything, straight from a release tag:

<!-- x-release-please-start-version -->
```bash
uvx --from git+https://github.com/CyberAgentAILab/CodeMeijin@v10.10.0 check-quality <file.py>
```
<!-- x-release-please-end -->

The installed package carries its own copy of the rule registry, `rules/*.json`, so this command needs no checkout of this repository. A checker run from a checkout reads the checkout's `rules/` instead.

## Rule levels

`levels` in the language file sets the level for each checked
rule. A violation whose rule has no entry uses `error`.
The table applies when all inputs are valid and at most one rule finds
a violation. A run with violations of several rules fails if its report
includes any `error` violation.

| Rule level | Violation found | Violation reported | Exit status |
| --- | --- | --- | --- |
| `error` | Yes | Yes | 1 |
| `warn` | Yes | Yes | 0 |
| `off` | Yes | No | 0 |
| `error` | No | No | 0 |
| `warn` | No | No | 0 |
| `off` | No | No | 0 |

A new or stricter rule can start at `warn` so consumers
see its violations before the rule starts failing CI.

## Automatic checks in Claude Code (PostToolUse hook)

The `quality-check-hook` entry point connects the detectors to Claude Code: it reads the PostToolUse event from stdin, runs `check-quality` on the edited file (Python files only), and on violations exits with status 2 so the report — including the `fix:` references — is fed back to Claude immediately, while the file is still fresh in its context. A violation of a rule at `warn` is fed back as well, so new code follows the rule before the rule fails CI.

The [plugin](../../docs/index.md#1-install-the-plugin) already runs this hook in Claude Code. If you installed the plugin, do not register the hook again: Claude would then check every edit twice.

A repository that does not install the plugin registers the hook in `.claude/settings.json`, pinned to a release tag of this repository — no files need to be copied, and upgrading is a one-line tag bump:

<!-- x-release-please-start-version -->
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "uvx --from git+https://github.com/CyberAgentAILab/CodeMeijin@v10.10.0 quality-check-hook",
            "timeout": 30,
            "statusMessage": "Checking Python quality guidelines"
          }
        ]
      }
    ]
  }
}
```
<!-- x-release-please-end -->

Requirements: [`uv`](https://docs.astral.sh/uv/) must be installed on each developer's machine. The first invocation fetches and builds the package from GitHub (cached afterwards, so allow one network round-trip within the 30s timeout); later invocations start instantly. Clean files and non-Python edits produce no feedback; if the settings file is new, open `/hooks` once (or restart Claude Code) so the configuration is loaded.

The hook hands its own arguments to `check-quality` unchanged, so the
`--exclude` patterns a repository uses elsewhere belong in the registered
command too — otherwise editing an excluded file draws feedback the CI job
would not report.

## On-demand sweeps in Claude Code (`/quality-fix` skill)

The hook covers files as they are edited; the `/quality-fix` skill covers
retrofitting existing code. [`skills/quality-fix/SKILL.md`](../../skills/quality-fix/SKILL.md)
states its procedure.

```text
/quality-fix src/mypackage/          # sweep a directory
/quality-fix src/mypackage/module.py # sweep specific files
/quality-fix                         # sweep .py files changed vs. the default branch
```

Repositories adopting these guidelines get the skill by installing the
plugin, as the [setup guide](../../docs/index.md#1-install-the-plugin)
describes.
