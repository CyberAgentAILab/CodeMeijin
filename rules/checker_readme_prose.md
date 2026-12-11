# Python Quality Analysis Tools

<!-- generated-notice -->

The `python_quality_analysis` package (under `src/`) provides CLI tools that automate detection of several violations in Python codebases. Within this repository, run them through `uv run`:

| Tool | Detects | Usage |
|------|---------|-------|
| `<!-- check-command -->` | Every rule the checker reports, in one run | `uv run <!-- check-command --> <path> [path ...]` |
| `<!-- call-graph-command -->` | The rules found by walking the call graph: delegation chains, parameter counts, nesting and guard expressions | `uv run <!-- call-graph-command --> <file.py>` |
| `<!-- count-command -->` | Oversized functions only | `uv run <!-- count-command --> <file.py> [file2.py ...]` |

`<!-- checked-rules-key -->` in `<!-- python-registry-path -->` declares which rules have detectors. The "<!-- checked-by-header -->" column of `<!-- python-rules-document -->` shows them beside each rule.

`<!-- check-command -->` takes files and directories. A directory argument is walked
for `*.py` files, so one path covers a whole package:

```bash
uv run <!-- check-command --> src tests
```

`<!-- exclude-flag --> GLOB` skips paths, and the flag repeats:

```bash
uv run <!-- check-command --> . <!-- exclude-flag --> 'examples/**' <!-- exclude-flag --> 'spec/**'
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

Every rule threshold these commands enforce is a parameter of the rule registry. `<!-- python-registry-path -->` states each one in the `<!-- parameters-key -->` of the smell it belongs to, so no number is written in the analyzer code. A project that wants its own limits copies `<!-- python-registry-path -->`, edits its `<!-- parameters-key -->`, and passes the copy:

```bash
uv run <!-- check-command --> <file.py> <!-- config-flag --> config/python-rules.json
```

The file `<!-- config-flag -->` names replaces `<!-- python-registry-path -->` whole, so each threshold has exactly one source. The file is checked against the rule registry before the run starts, and a file that breaks the registry's schema stops the run with exit status <!-- rejected-exit -->. No flag states a threshold.

A copy may state the guideline release it is written for in `<!-- guideline-version-key -->`, as `<!-- python-registry-path -->` does. The checker compares that value with its own version by exact match, because a rule ID can mean something else in another release. A different version stops the run with exit status <!-- rejected-exit --> and names both versions:

```text
<!-- version-mismatch-error -->
```

The comparison runs before the schema check. A file written for another release can break the current schema, for example by naming a retired rule ID, and it still gets this message rather than the schema error.

A copy without `<!-- guideline-version-key -->` is read without this comparison.

See [Rule levels](#rule-levels) to configure which violations are reported
and which fail the run.

How far the call graph reaches is a budget, not a rule: `<!-- max-depth-key -->` in `<!-- budgets-file -->`, which ships with the package. `<!-- budgets-flag -->` names a file that replaces it, in the same shape:

```json
{
  "<!-- max-depth-key -->": 8
}
```

`<!-- max-depth-key -->` has exactly one source as well, so `<!-- max-depth-flag -->` stops the run with exit status <!-- rejected-exit -->.

Runnable violation/compliant sample pairs for every detectable smell live in [`examples/quality-analysis/`](../../examples/quality-analysis/README.md) — point `<!-- check-command -->` at them to see each detector fire, and stay silent on the refactored counterparts.

All three tools accept `<!-- json-format-flag -->` for machine-readable output. The report's `<!-- report-key -->` array holds one record per finding. Each record holds the fields <!-- record-fields -->. A record of `<!-- check-command -->` also holds `<!-- field-level -->`, the level of the rule it breaks. The `<!-- field-fix-ref -->` field names the page of the matching [transformation](../../docs/transformations/README.md), so automated consumers such as a Claude Code hook can jump straight to the fix guidance.

`<!-- count-command -->` exits with status <!-- violations-exit --> when it reports a violation. `<!-- call-graph-command -->` exits with status <!-- call-graph-exit --> when it reports a <!-- failing-severities --> violation, and when it finds no function from the entry point.

`<!-- check-command -->` parses every file it is given before it analyzes any. If a file cannot be read or parsed as UTF-8 Python, the checker names the file and exits with status <!-- rejected-exit --> before producing a report.

Other repositories can run the combined checker without installing anything, straight from a release tag:

<!-- x-release-please-start-version -->
```bash
uvx --from git+https://github.com/CyberAgentAILab/CodeMeijin@v<!-- release-version --> <!-- check-command --> <file.py>
```
<!-- x-release-please-end -->

The installed package carries its own copy of the rule registry, `rules/*.json`, so this command needs no checkout of this repository. A checker run from a checkout reads the checkout's `rules/` instead.

## Rule levels

`<!-- levels-key -->` in the language file sets the level for each checked
rule. A violation whose rule has no entry uses `<!-- default-level -->`.
The table applies when all inputs are valid and at most one rule finds
a violation. A run with violations of several rules fails if its report
includes any `<!-- level-error -->` violation.

| Rule level | Violation found | Violation reported | Exit status |
| --- | --- | --- | --- |
| `<!-- level-error -->` | Yes | Yes | 1 |
| `<!-- level-warn -->` | Yes | Yes | 0 |
| `<!-- level-off -->` | Yes | No | 0 |
| `<!-- level-error -->` | No | No | 0 |
| `<!-- level-warn -->` | No | No | 0 |
| `<!-- level-off -->` | No | No | 0 |

A new or stricter rule can start at `<!-- level-warn -->` so consumers
see its violations before the rule starts failing CI.

## Automatic checks in Claude Code (PostToolUse hook)

The `<!-- hook-command -->` entry point connects the detectors to Claude Code: it reads the PostToolUse event from stdin, runs `<!-- check-command -->` on the edited file (Python files only), and on violations exits with status <!-- hook-exit --> so the report — including the `<!-- fix-label -->` references — is fed back to Claude immediately, while the file is still fresh in its context. A violation of a rule at `<!-- level-warn -->` is fed back as well, so new code follows the rule before the rule fails CI.

The [plugin](../../docs/index.md#1-install-the-plugin) already runs this hook in Claude Code. If you installed the plugin, do not register the hook again: Claude would then check every edit twice.

A repository that does not install the plugin registers the hook in `.claude/settings.json`, pinned to a release tag of this repository — no files need to be copied, and upgrading is a one-line tag bump:

<!-- x-release-please-start-version -->
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": <!-- hook-matcher -->,
        "hooks": [
          {
            "type": "command",
            "command": "uvx --from git+https://github.com/CyberAgentAILab/CodeMeijin@v<!-- release-version --> <!-- hook-command -->",
            "timeout": <!-- hook-timeout -->,
            "statusMessage": "Checking Python quality guidelines"
          }
        ]
      }
    ]
  }
}
```
<!-- x-release-please-end -->

Requirements: [`uv`](https://docs.astral.sh/uv/) must be installed on each developer's machine. The first invocation fetches and builds the package from GitHub (cached afterwards, so allow one network round-trip within the <!-- hook-timeout -->s timeout); later invocations start instantly. Clean files and non-Python edits produce no feedback; if the settings file is new, open `/hooks` once (or restart Claude Code) so the configuration is loaded.

The hook hands its own arguments to `<!-- check-command -->` unchanged, so the
`<!-- exclude-flag -->` patterns a repository uses elsewhere belong in the registered
command too — otherwise editing an excluded file draws feedback the CI job
would not report.

## On-demand sweeps in Claude Code (`/<!-- quality-fix-skill-name -->` skill)

The hook covers files as they are edited; the `/<!-- quality-fix-skill-name -->` skill covers
retrofitting existing code. [`<!-- quality-fix-skill-file -->`](<!-- quality-fix-skill-link -->)
states its procedure.

```text
/<!-- quality-fix-skill-name --> src/mypackage/          # sweep a directory
/<!-- quality-fix-skill-name --> src/mypackage/module.py # sweep specific files
/<!-- quality-fix-skill-name -->                         # sweep .py files changed vs. the default branch
```

Repositories adopting these guidelines get the skill by installing the
plugin, as the [setup guide](../../docs/index.md#1-install-the-plugin)
describes.
