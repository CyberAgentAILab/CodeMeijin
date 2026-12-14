<!--pytest-codeblocks:skipfile-->
# Setting Up Repository Rules, Validation, and Automated Releases

Use this guide when setting up a GitHub repository that follows the
[Git workflow](workflow.md#development-workflow). Generate and merge the
validation workflows first. A repository administrator can then configure
GitHub to require those checks for merges into the default branch.

## Overview

This repository provides shared GitHub Actions and reusable workflows for:

1. **Commit message linting** - Validates that every commit uses a type listed in `release-please-config.json` (`changelog-sections`), the single source of truth for allowed commit types
2. **Branch name validation** - Enforces branch naming convention: `<type>/<issue-number>-<description>`
3. **Pull request title validation** - Checks the Conventional Commit title that becomes the squash commit subject
4. **Automated releases** - Creates releases and changelogs based on commit messages
5. **Python quality check** (opt-in) - Runs the guideline quality detectors over every tracked Python file

**Key Feature**: The setup script generates all necessary workflow and configuration files from templates, ensuring consistency across all derivative repositories.

**What Gets Generated**:

- `.github/workflows/lint-commit.yml` - Commit validation workflow
- `.github/workflows/validate-branch-name.yml` - Branch name validation workflow
- `.github/workflows/validate-pr-title.yml` - Pull request title validation workflow
- `.github/workflows/release-please.yml` - Release automation workflow (optional)
- `.github/workflows/check-python-quality.yml` - Python quality check workflow (opt-in, via `--with-python-quality`)
- `release-please-config.json` - **Single source of truth for allowed commit types** (via `changelog-sections`); also configures release automation. Always generated.
- `.release-please-manifest.json` - Version manifest (optional)
- `.gitignore` - Adds the worktree directory to the ignore list

## Quick Setup

This guideline should be added to a `coding_guideline/` directory in your repository—via plain clone or as a submodule (see [Getting Started](../index.md)). If you haven't added it yet:

=== "Git Clone (recommended)"

    ```bash
    git clone git@github.com:CyberAgentAILab/CodeMeijin.git coding_guideline
    echo "coding_guideline/" >> .gitignore
    ```

=== "Git Submodule"

    ```bash
    git submodule add git@github.com:CyberAgentAILab/CodeMeijin.git coding_guideline
    git submodule update --init --recursive
    ```

Then run the setup script from your repository root:

```bash
# Simple/documentation projects
./coding_guideline/scripts/setup-derivative-repo.sh

# Python projects (add --with-python-quality to also gate PRs on the quality detectors)
./coding_guideline/scripts/setup-derivative-repo.sh --type python --package my-package --with-python-quality

# Node.js projects
./coding_guideline/scripts/setup-derivative-repo.sh --type node --package my-app

# Validation without release automation
./coding_guideline/scripts/setup-derivative-repo.sh --skip-releases
```

**Script Options:**

- `--type TYPE` - Release type: simple, python, node, go, rust (default: simple)
- `--package NAME` - Package name for releases (default: current directory name)
- `--skip-releases` - Set up validation without release automation
- `--with-python-quality` - Also add the Python quality check workflow (opt-in; only useful for repositories that contain Python)
- `--help` - Show help message

**After running the script:**

- Use `git diff` to review the generated workflow files
- The generated files include detailed inline comments explaining each section
- Modify the workflow files if needed (e.g., to use a fork or specific branch)
- If release automation is enabled, check how to
  [start checks on release pull requests](#allow-release-please-pull-requests-to-run-checks).
- Open and merge a pull request with the generated files. The title check
  reads the commit types from the target branch, so it needs
  `release-please-config.json` on that branch to pass.
- Open a test pull request and verify that the generated checks run. Then
  follow [Repository settings](#repository-settings) to require them.

## What's Automated?

The setup script generates all necessary files from templates in the guideline repository:

**Workflow Files** (`.github/workflows/`):

- `lint-commit.yml` - Runs the shared commit validation action
- `validate-branch-name.yml` - Runs the shared branch name validation action
- `validate-pr-title.yml` - Calls reusable workflow for pull request title validation
- `release-please.yml` - Calls reusable workflow for release automation (optional)
- `check-python-quality.yml` - Runs the shared Python quality action (opt-in)

**Configuration Files**:

- `release-please-config.json` - Lists the allowed commit types in `changelog-sections` (the single source of truth the commit-lint workflow enforces), plus your package name and release type. Always generated.
- `.release-please-manifest.json` - Current version from your git tags (optional)

**How It Works**:

1. Script detects your current version from git tags (or defaults to 0.1.0)
2. Copies template files from guideline repository
3. Customizes them with your package name, release type, and current version
4. You review with `git diff`, then commit them to your repository

**Benefits**:

- ✅ Configuration is explicit and visible in your repository
- ✅ Easy to debug and customize
- ✅ Validation uses the reusable workflows and their bundled composite actions without a separate credential
- ✅ Clear git history of configuration changes
- ✅ Can validate commits locally with the bundled validator script

## Advanced Use Cases

### Using a Fork

If you're using a fork of the guideline repository, update the workflow file references:

For example, change the action reference in `.github/workflows/lint-commit.yml`:
<!-- x-release-please-start-version -->
```yaml
- uses: YourOrg/YourFork/.github/actions/validate-commit-messages@v10.10.0
```
<!-- x-release-please-end -->

### Bootstrap from Existing History

For repositories with existing commit history before adopting these workflows, add the `bootstrap-sha` input to `.github/workflows/release-please.yml`:

<!-- x-release-please-start-version -->
```yaml
jobs:
  release:
    uses: CyberAgentAILab/CodeMeijin/.github/workflows/release-please-reusable.yml@v10.10.0
    with:
      bootstrap-sha: 'abc123...'  # Your most recent commit SHA before adopting this workflow
```
<!-- x-release-please-end -->

## Repository settings

From the derivative repository root, run the following command after merging
the generated files into the default branch. The command uses the
repository's `origin` remote on github.com. It requires `jq`, an authenticated
GitHub CLI (`gh`), repository administrator access, and a
[GitHub plan that supports rulesets for the repository](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets).

```bash
./coding_guideline/scripts/setup-derivative-repo.sh --configure-github
```

The command sets these GitHub options:

- Allows squash merges for [feature branches](workflow.md#6-merge-with-squash-strategy)
  and merge commits for [milestone branches](workflow.md#milestone-integration-branch).
  GitHub disables rebase merges. The squash commit uses the pull request
  title as its subject and the pull request description as its body.
- Deletes the source branch after merge, as in the
  [feature branch merge command](workflow.md#6-merge-with-squash-strategy).
- Creates or updates the `codemeijin` ruleset. The ruleset
  protects the default branch from deletion and force pushes. It requires
  [pull requests](workflow.md#5-create-pull-request) and the commit, branch name,
  and pull request title checks. Approvals are
  [optional in the Git workflow](workflow.md#6-merge-with-squash-strategy).
  The ruleset also requires the Python quality check when its workflow is
  on the default branch.

The script manages the rules in the named ruleset. Use a separate ruleset
for repository-specific requirements. Re-run the command to update the
managed ruleset after adding the Python quality workflow. You can inspect
the resulting configuration under **Settings → General → Pull Requests**
and **Settings → Rules → Rulesets**.

### Allow Release Please pull requests to run checks

The generated Release Please workflow uses the repository's `GITHUB_TOKEN`
by default. Allow GitHub Actions to create pull requests under **Settings →
Actions → General → Workflow permissions**. Workflows triggered when this
token opens or updates a pull request may need approval before their checks
run. If GitHub requests approval, approve the runs on the release pull
request so that required checks can report their results.
[GitHub Actions workflow triggers](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow).

To start checks automatically, save a fine-grained personal access token under
**Settings → Secrets and variables → Actions**. Use the repository secret name
in the [release template's secret mapping](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/release-please.yml#L64-L69).
Use a dedicated release account and scope the token to the derivative
repository. Grant the token read and write access to **Contents** and
**Pull requests**.

To see which checks apply to a release pull request, review the conditions in
the generated workflow templates for
[branch names](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/validate-branch-name.yml),
[commit messages](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/lint-commit.yml),
[Python quality](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/check-python-quality.yml), and
[pull request titles](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/validate-pr-title.yml).

### Verify the release PR author from the release workflow

When a derivative repository configures a personal access token for release
automation, its [generated release workflow](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/release-please.yml)
asks GitHub for the token owner's account ID and runs Release Please on pushes
to the default branch. After Release Please
opens or updates the PR, the workflow checks that GitHub reports the token
owner as the PR author. It then publishes a GitHub Actions artifact whose name
identifies the PR number, author ID, and head commit.

The [verification action](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/actions/verify-release-pr/action.yml)
queries GitHub with the validation job's read-only Actions token. It accepts
the artifact only when a successful run of the release workflow published it
from a commit in the default branch's history. The verification action also
requires GitHub to have recorded a push of the exact PR head by the same
account. A contributor push to that branch under a different account must pass
the normal branch validation. The verification action waits briefly for the
artifact and push run when GitHub starts the PR checks first. If the artifact
expires, a subsequent verified release update can publish a new record.

In derivative repositories, the generated branch-name and commit-message
workflows use the release-record check to decide whether to apply the release
PR exemption. When enabled, the [Python quality workflow](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/check-python-quality.yml)
runs on release PRs too. The [release template's credential check](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/release-please.yml#L43-L54)
controls whether the workflow publishes release records. See the
[reusable release workflow's inputs and secrets](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/release-please-reusable.yml#L3-L12)
for the scope of each record and the credential it requires.

If you maintain custom workflows, use a guideline revision that supports
release records and follow these steps:

1. Keep the release caller at `.github/workflows/release-please.yml`. Follow
   the [release template's jobs](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/release-please.yml#L43-L75)
   for the release permissions, credential mapping, and job that records the
   push actor and commit.
2. Use the [verification action's output](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/actions/verify-release-pr/action.yml#L3-L6)
   for the exemption. Follow the permissions and step conditions in the
   [branch-name template](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/validate-branch-name.yml#L23-L38)
   and the [commit-message template](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/lint-commit.yml#L28-L49).
3. If you call the reusable branch validator, pass the result to its
   [release verification input](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/validate-branch-name-reusable.yml#L10-L16).
   Preserve the required check's existing job name.

If the configured token's account opened a release PR before record verification
was enabled, the next releasable change can update the PR and publish a record.
If a different account opened the PR, close it so Release Please can open a PR
under the configured account. Closing and recreating the PR also works when a
release must proceed before another releasable change.

## Verification

### Test Commit Message Linting

1. Create a branch with a commit that violates conventions:
   ```bash
   git checkout -b test/bad-commit
   echo "test" >> README.md
   git add README.md
   git commit -m "bad commit message"  # This violates the convention
   git push origin test/bad-commit
   ```

2. Create a pull request - the workflow will fail with a helpful error message

3. Fix it:
   ```bash
   git commit --amend -m "test: verify commit linting works"
   git push --force
   ```

### Test Branch Name Validation

1. Create a branch with an invalid name:
   ```bash
   git checkout -b my-feature-branch  # Invalid: missing type and issue number
   echo "test" >> README.md
   git add README.md
   git commit -m "test: verify branch validation"
   git push origin my-feature-branch
   ```

2. Create a pull request - the workflow will fail with a helpful error message showing:
   - The expected format: `<type>/<issue-number>-<description>`
   - Valid types (see [Branch Naming Conventions](workflow.md#branch-naming-conventions))
   - Examples of correct and incorrect branch names

3. Fix it by creating a properly named branch:
   ```bash
   git checkout -b test/1-verify-branch-validation
   git cherry-pick my-feature-branch  # Or re-commit your changes
   git push origin test/1-verify-branch-validation
   ```

4. Create a new PR from the correctly named branch - validation should pass

**Common validation failures:**

- ❌ `my-feature` - Missing type and issue number
- ❌ `feature/1-my-feature` - Wrong type (use `feat` not `feature`)
- ❌ `feat/my-feature` - Missing issue number
- ❌ `feat/1` - Missing description
- ❌ `feat/1-My-Feature` - Use lowercase with hyphens
- ✅ `feat/1-my-feature` - Correct format

### Test the Python Quality Check

Only relevant when you set up the check with `--with-python-quality`.

1. On a branch, add a deliberate violation of a rule configured to fail the
   check. See the [checker manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md)
   for rule levels. This example uses [SMELL-C1](../smells/SMELL-C1.md) with
   the shipped settings:
   ```bash
   git checkout -b test/1-verify-quality-check
   {
     echo "def add_steps(value):"
     for step in $(seq 11); do echo "    step$step = value + $step"; done
     echo "    return step11"
   } > sample.py
   git add sample.py
   git commit -m "test: verify python quality check"
   git push origin test/1-verify-quality-check
   ```

2. Create a pull request - the check fails and prints each violation with its
   smell ID, location, and a link to the recommended fix.

3. Fix the violation (split the function) and push again - the check passes.

#### The check reads the whole repository

The check runs over every tracked `.py` file, not only the files the pull
request changed. Two reasons:

- It matches the scope `flake8` and `mypy` already use, so one rule covers
  every check in the repository.
- SMELL-C4 delegation chains are reported at the chain's *entry point*, which
  can sit in a file the pull request never touched. Turning a middle function
  into a bare `return other(...)` is what creates the violation, and a
  diff-only run would not load the file where it gets reported.

The practical consequence: **adopt the check on a repository that already
passes it.** On an existing codebase, run the checker locally first and either
fix what it finds or list those paths under `exclude-paths`:

<!-- x-release-please-start-version -->
```yaml
- uses: CyberAgentAILab/CodeMeijin/.github/actions/check-python-quality@v10.10.0
  with:
    exclude-paths: |
      examples/**
      vendor/**
```
<!-- x-release-please-end -->

Each glob is matched whole against a repository-relative path and against every
directory above it, so `examples/**` skips that entire tree. Deliberate
violation fixtures and vendored third-party code are the usual entries.

#### The action tag selects the checker version

Pin the action in the generated workflow to a release tag. The action runs
the checker from the corresponding guideline release:

- A rule change on the guideline's `main` branch reaches your repository only
  when you move the tag.
- An action reference that uses `@main` runs the checker from the commit on
  `main`, including unreleased changes. Use a release tag to keep the checker
  compatible with a language file written for that release.

The action runs the detectors from its own bundled copy. The checkout step
uses the workflow's read-only token to check out the caller's repository.

#### Decide the verdict in your own job

The generated workflow uses the default verdict described in the
[quality action's `fail-on-violation` input](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/actions/check-python-quality/action.yml).
To apply your own policy, have the action write a JSON report and add a step
that reads it and decides the job's result:

<!-- x-release-please-start-version -->
```yaml
jobs:
  check-python-quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: CyberAgentAILab/CodeMeijin/.github/actions/check-python-quality@v10.10.0
        with:
          report-path: quality.json
          fail-on-violation: 'false'
      # Your own script reads quality.json and sets the job's verdict.
      - run: python3 scripts/apply_quality_policy.py quality.json
```
<!-- x-release-please-end -->

- `report-path` names the file the action writes, relative to the repository
  root. The file holds the report of `check-quality --format json`. With no
  tracked Python file, it holds an empty `violations` list.
- `fail-on-violation: 'false'` leaves the verdict to your next step. The action
  still fails when the checker refuses the language file, because the checker
  then writes no report: the file is invalid, or it is written for another
  guideline version.
- Pin the action to a release tag, as with the workflow.

### Test Automated Releases

1. Merge a PR with `feat:` or `fix:` commits to your main branch

2. Release Please will automatically:
   - Create a "release PR" with updated changelog and version
   - When you merge the release PR, it creates a GitHub release with a tag

## Local Development Setup (Optional)

### Validate Commits Locally

The commit-lint workflow reads the allowed types from `release-please-config.json`
and rejects anything not listed there. Run the same check locally with the bundled
validator (Python 3.10+, no extra dependencies):

```bash
# Validate every commit on your branch against main
python3 coding_guideline/scripts/validate_commit_messages.py \
  --config release-please-config.json --base origin/main --head HEAD

# Validate a single message
python3 coding_guideline/scripts/validate_commit_messages.py \
  --config release-please-config.json --message "feat: add thing"
```

Git's auto-generated subjects are handled in two categories:

- **Workflow noise — always accepted**: `Merge …`, `fixup! …`, `squash! …`,
  `amend! …`. In a squash-merge workflow these subjects are erased before they
  reach your main branch (in a merge-commit workflow `Merge …` does land on
  main, but it carries no release semantics either way). Rejecting them would
  only break updating a PR branch with `git merge main` or GitHub's
  **Update branch** button — both are supported without any configuration.
- **Release-semantic — rejected by default**: `Revert "…"` and `Reapply "…"`.
  These survive a squash merge as the PR's final subject, but Release Please
  ignores them: the revert would appear in no changelog and never trigger a
  version bump. Rewrite them as conventional commits instead (`revert: …` for
  a revert; `feat: …`/`fix: …` for a reapply). Pass `--allow-revert-commits`
  (workflow input: `allow-revert-commits: true`) only if your repository does
  not rely on Release Please's changelog and version automation.

**Known friction**: subjects that GitHub's web UI generates by default
(`Update README.md`, `Create …`, `Delete …`, `Add files via upload`) are
rejected. Unlike merge commits they describe substantive changes, so type a
conventional subject (e.g. `docs: update README.md`) when committing from the
web editor.

### Add a commit-msg Hook (Optional)

To validate each message as you commit, create `.git/hooks/commit-msg`
(make it executable with `chmod +x`):

```sh
#!/bin/sh
# Validate the commit subject against the allowed types.
python3 coding_guideline/scripts/validate_commit_messages.py \
  --config release-please-config.json \
  --message "$(head -n 1 "$1")"
```

Now every commit is validated locally before it is created.

### Validate Branch Names Before Pushing

Before creating a pull request, check if your branch name follows the convention. This catches naming issues early, before the CI workflow runs.

**Quick check**:
```bash
./coding_guideline/scripts/validate-branch-name.sh "$(git branch --show-current)"
```

> **Note**: the validator requires [`jq`](https://jqlang.github.io/jq/download/) (e.g. `brew install jq` or `apt install jq`). It prints an install hint if `jq` is missing.

**Example output for valid branch**:
```
✅ Branch name is valid: feat/42-user-authentication
```

When a branch name is invalid, the validator prints the expected format, the list of valid types (generated from `config/branch-types.json`), and correct/incorrect examples.

See [Branch Naming Conventions](workflow.md#branch-naming-conventions) for the authoritative list.

**Add a git alias for convenience**:
```bash
git config alias.check-branch '!./coding_guideline/scripts/validate-branch-name.sh "$(git branch --show-current)"'

# Now you can use:
git check-branch
```

**Tip**: Check your branch name right after creating it to avoid having to rename later.

## Troubleshooting

### Workflow Not Running

**Issue:** Workflow doesn't trigger on pull requests

**Solution:**

- Verify the workflow file is in `.github/workflows/`
- Check the `on:` trigger matches your use case
- Ensure the repository has Actions enabled in Settings → Actions
- For reusable workflows, ensure the guideline repository is accessible (public repos work automatically)
- If the guideline repository is private or internal, allow other repositories to use its workflows and actions in **Settings → Actions → General → Access**. GitHub needs this access to load the checks from the guideline repository.
- The `CODING_GUIDELINE_TOKEN` secret is obsolete: branch-name validation no longer checks out the guideline repository, so the secret can be removed from derivative repositories (callers that still pass it keep working; the value is ignored)

### Commit Validation Fails

**Issue:** Valid commit messages fail validation

**Solution:**

- Ensure commit message follows: `type: description` or `type(scope): description`
- Common types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`
- Examples:
  - ✅ `feat: add user authentication`
  - ✅ `fix(api): handle null response`
  - ❌ `added new feature` (missing type)
  - ❌ `feat:add feature` (missing space after colon)

### Branch Name Validation Fails

**Issue:** Valid branch names fail validation

**Solution:**

- Ensure branch name follows: `<type>/<issue-number>-<description>`
- Valid types: see [Branch Naming Conventions](workflow.md#branch-naming-conventions)
- Issue number must be numeric (not "issue-123", just "123")
- Description must be lowercase with hyphens (no underscores or capitals)
- Examples:
  - ✅ `feat/42-user-authentication`
  - ✅ `fix/123-database-connection`
  - ✅ `docs/5-update-readme`
  - ❌ `feature/42-new-feature` (use `feat` not `feature`)
  - ❌ `feat/issue-42-auth` (issue number should be numeric only)
  - ❌ `feat/42-User-Auth` (use lowercase)
  - ❌ `feat/42-user_auth` (use hyphens not underscores)
  - ❌ `feat/new-feature` (missing issue number)

**Note:** If you need to create a branch without an issue number for trivial changes (typos, formatting), create an issue first. This maintains traceability as specified in the workflow guidelines.

### Release Please Not Creating Releases

**Issue:** Commits merged but no release PR created

**Solution:**

- Ensure commits use conventional format (`feat:`, `fix:`, etc.)
- When using `GITHUB_TOKEN`, check the job's permissions in the
  [release workflow template](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/release-please.yml#L56-L69).
  When using a personal access token, check the
  [repository access and permissions for that token](#allow-release-please-pull-requests-to-run-checks).
- Verify the workflow triggers on push to your main branch
- Verify `release-please-config.json` and `.release-please-manifest.json` exist in your repository
- Check GitHub Actions logs for specific errors

### Configuration Files Missing

**Issue:** Workflow fails with "configuration file not found" error

**Solution:**

- Ensure you ran the setup script and committed all generated files
- Required file for commit validation: `release-please-config.json` (its `changelog-sections` defines the allowed types)
- Required files for releases: `release-please-config.json`, `.release-please-manifest.json`
- Re-run the setup script if files are missing:
  ```bash
  ./coding_guideline/scripts/setup-derivative-repo.sh --type <your-type> --package <your-package>
  ```

## References

- [Conventional Commits Specification](https://www.conventionalcommits.org/)
- [Release Please Documentation](https://github.com/googleapis/release-please)
- [GitHub Actions Reusable Workflows](https://docs.github.com/en/actions/using-workflows/reusing-workflows)
- [Semantic Versioning](https://semver.org/)

## Examples

See the [CodeMeijin repository](https://github.com/CyberAgentAILab/CodeMeijin) itself for working examples:

**Configuration Files**:

- [`release-please-config.json`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/release-please-config.json) - Release Please configuration
- [`.release-please-manifest.json`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.release-please-manifest.json) - Version manifest

**Workflow Files**:

- [`.github/workflows/lint-commit.yml`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/lint-commit.yml) - Commit validation
- [`.github/workflows/validate-branch-name.yml`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/validate-branch-name.yml) - Branch name validation
- [`release-please.yml` setup template](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/scripts/setup-derivative/workflows/release-please.yml) - Release automation for derivative repositories

**Reusable Workflows** (used by derivative repos):

- [`.github/workflows/lint-commit-reusable.yml`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/lint-commit-reusable.yml) (runs the bundled `.github/actions/validate-commit-messages` composite action, which ships the validator script)
- [`.github/workflows/validate-branch-name-reusable.yml`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/validate-branch-name-reusable.yml) (runs the bundled `.github/actions/validate-branch-name` composite action, which ships the validation script)
- [`.github/workflows/release-please-reusable.yml`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/release-please-reusable.yml)
- [`.github/workflows/check-python-quality-reusable.yml`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/.github/workflows/check-python-quality-reusable.yml) (runs the bundled `.github/actions/check-python-quality` composite action, which ships the `python_quality_analysis` detectors)

## Questions or Issues?

If you encounter issues or have questions:

1. Check the [workflow.md](./workflow.md) for commit message guidelines
2. Review GitHub Actions logs for specific error messages
3. Open an issue in the CodeMeijin repository
