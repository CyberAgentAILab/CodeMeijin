<!--pytest-codeblocks:skipfile-->
# Git Workflow Guidelines

## Overview: Development Hierarchy

This document describes the git workflow for implementing features and fixes. It assumes project specifications and requirements have already been defined through your team's planning process (README, PRDs, design docs, project management tools, meetings, etc.).

The git workflow operates at four levels:

1. **Commits** (Implementation changes)
2. **Issues & Pull Requests** (Task tracking)
3. **Milestones** (Grouping & progress tracking)
4. **Releases** (Version packaging)

```
📋 Project Planning — decisions live here, OUTSIDE the git workflow
  ├─ README, documentation, PRD, ADRs
  ├─ Priority calls, scope decisions, roadmap (JIRA, Linear, meetings, discussions)
  └─ Bug reports, user feedback
     └─ What to build and why is a human decision; an AI agent does not make it.

  ↓ decisions become trackable as

📝 Issues & Pull Requests ← Git workflow starts here
  ↓ implemented through
💻 Commits (Conventional Commits format)
  ↓ grouped into
🎯 Milestones (Time-bound goals)
  ↓ released as
📦 Versions (Semantic Versioning)

📊 Project Board (GitHub Projects v2) — a projection of the state above,
   kept in sync with issues/PRs by an AI agent as bookkeeping.
   See "AI Agents and the Project Board" below.
```

## From Project Decisions to Issues

Project specifications, features, and fixes are defined through various means:

- **Documentation**: README, design docs, Architecture Decision Records
- **Project management tools**: JIRA, Linear, GitHub Projects, Trello
- **Communication**: Team meetings, discussions, Slack, forums
- **Feedback**: Bug reports, user requests, support tickets

**Once a decision is made to work on something, create a GitHub Issue to track it.** This is where the git workflow begins.

### Issue Creation Principles

When creating GitHub issues, include sufficient context so that work can be resumed in future sessions - even by someone (or an AI assistant) who wasn't involved in the initial discussion.

#### Write for a first-time reader

Write issue and PR descriptions so a reader unfamiliar with the repository can
understand the work without the original conversation. Use plain language and
short sentences. Explain project-specific terms, IDs and abbreviations before
using them; identify what a value represents and where it comes from. Give a
small concrete example when it makes the problem or behavior easier to grasp.

State the problem and purpose first. In an issue, explain the current behavior,
the desired outcome and how to tell when the work is done. In a PR, explain what
changed and how behavior changes after merging, including relevant failure
cases and compatibility effects. Distinguish work in this PR from work left for
later. Link supporting material without making the reader depend on it for the
basic explanation. Keep technical details and test results that help a reader
understand or review the change; omit unrelated history and repeated details.

#### Essential Information

Every issue should capture:

**1. Implementation Context (The "Why")**

Explain the background, motivation, and reasoning behind the work:

- What problem are we solving?
- Why is this important now?
- What are the business/technical drivers?
- What alternatives were considered and rejected?

**Example:**
```markdown
## Context
Our mobile users in regions with 2G/3G connectivity experience timeouts
when loading product catalogs. Analytics show 23% of users abandon the
app during initial load. We need to implement pagination to reduce
payload size and improve performance for bandwidth-constrained users.

We considered lazy loading with infinite scroll, but pagination provides
better control for users to bookmark specific pages and improves SEO
for catalog pages.
```

**2. Dependencies and Blockers**

Document relationships and constraints:

- Related issues (links with `#123` notation)
- Prerequisite work that must be completed first
- Known blockers or limitations
- External dependencies (APIs, libraries, services)
- Team members or stakeholders involved

**Example:**
```markdown
## Dependencies
- Blocked by: #145 (database migration must complete first)
- Relates to: #132 (API versioning strategy)
- Depends on: Authentication service deployment (scheduled Jan 15)

## Constraints
- Must maintain backward compatibility with v1 API clients
- Cannot exceed 200ms p95 latency requirement
- Mobile team needs 2 weeks notice before API changes
```

**3. Acceptance Criteria**

Define what "done" means:

- Specific, measurable outcomes
- Test requirements
- Performance benchmarks
- Documentation needs

**Example:**
```markdown
## Acceptance Criteria
- [ ] API returns paginated results (max 50 items per page)
- [ ] Response includes pagination metadata (current page, total pages)
- [ ] Performance: p95 latency < 200ms
- [ ] Unit test coverage ≥ 90%
- [ ] API documentation updated with pagination examples
- [ ] Backward compatible with v1 clients (version header detection)
```

**4. Architecture Diagram (When Applicable)**

Include a Mermaid diagram when the issue involves:

- A component embedded in a non-trivial or multi-layered architecture
- Work that crosses system or module boundaries
- A scope that isn't clear from the title and text alone

The diagram should show:

- The **target component** (highlight it clearly)
- Its **immediate neighbors** (what calls it, what it calls, what it sits beside)
- Relevant **boundaries** (service edges, module lines, layer separations)

Do not map the entire system — just enough context to orient a reader unfamiliar with the area.

**Example:**
```mermaid
graph TD
    A[API Gateway] --> B[AuthService]
    A --> C[ProductService]
    C --> D[CatalogPaginator - target]
    D --> E[(ProductDB)]
    D --> F[CacheLayer]

    classDef targetNode fill:#fff3cd,stroke:#ff9800,stroke-width:2px;
    class D targetNode;
```

#### When Technical Details Are Known vs Unknown

**Include specific technical details when they're known or required:**

For example, an issue to update a specific API endpoint should include:

- The exact API endpoint path (e.g., `/api/v2/products`)
- Current vs desired behavior
- Specific parameters or response fields to modify
- File locations if known (e.g., `src/api/products.ts`)

**Keep details flexible when they're not yet determined:**

When you don't know the implementation details yet, focus on the "what" and "why":

- What problem needs solving
- Why it's important
- What constraints exist
- What success looks like

Avoid forcing premature technical specifications when:

- Multiple implementation approaches are viable
- The best solution will emerge during development
- Technical design decisions haven't been made yet

**Add details progressively as you implement:**

As you develop, **add implementation details as issue comments** (see [Document Design Decisions](#4-document-design-decisions)):

- Technical specifications (data formats, algorithms)
- Design rationale (why you chose solution A over B)
- Code structure decisions
- Library or tool choices
- Performance considerations

This creates a living record of decisions made during development.

#### Session Continuity Example

**Good issue (enables resumption):**
````markdown
## Title: Implement pagination for product catalog API

## Context
Mobile users in low-bandwidth regions (23% of user base) experience
timeouts loading full catalog. Current API returns all 5000+ products
in single response (~2.5MB payload). Need pagination to improve
performance and user experience.

## Business Requirements
- Reduce initial load time for mobile users
- Support bookmarking specific catalog pages
- Maintain SEO indexability of product pages

## Dependencies
- Must be backward compatible with v1 API clients (use version header)
- Coordinate with mobile team: they need 2 weeks notice before changes
- Related to #132 (API versioning strategy - refer to decisions there)

## Constraints
- p95 latency must stay < 200ms
- Cannot break existing v1 clients (30% of traffic)
- Must deploy before Q2 (marketing campaign starts April 1)

## Architecture
```mermaid
graph TD
    Client[Mobile Client] --> GW[API Gateway]
    GW --> PS[ProductService - target]
    PS --> DB[(ProductDB)]
    PS --> Cache[Redis Cache]

    classDef targetNode fill:#fff3cd,stroke:#ff9800,stroke-width:2px;
    class PS targetNode;
```
The target is `ProductService`; the paginator lives inside it. Mobile clients hit the gateway, which forwards to this service. No other service is affected.

## Acceptance Criteria
- [ ] API supports page and page_size query parameters
- [ ] Response includes pagination metadata (page, total_pages, total_items)
- [ ] Default page size: 50 items
- [ ] Max page size: 100 items (prevent abuse)
- [ ] Version header detection for backward compatibility
- [ ] Unit test coverage ≥ 90%
- [ ] API docs updated with examples
- [ ] Performance verified: p95 < 200ms with 100 concurrent requests
````

With this issue, someone can:

- Understand why pagination is needed (business context)
- Know the constraints (backward compatibility, performance)
- Identify what else needs attention (mobile team coordination)
- Verify when the work is complete (clear acceptance criteria)
- Find related context (linked issues)

**Poor issue (difficult to resume):**
```markdown
## Title: Add pagination

Add pagination to the API.

## Acceptance Criteria
- [ ] Implement pagination
- [ ] Write tests
```

This issue lacks:

- Why pagination is needed
- What constraints exist
- What "pagination" means specifically
- How to know if it's done correctly
- What else to consider

#### Example: Feasibility check with an external dependency

State what must be in place before the test can start and who can help confirm
it. If you know of useful work that can start earlier, state what it needs.
Explain whether the investigation requires a successful test or can conclude
with enough evidence to make the next decision.

```markdown
## Title: Check whether the existing importer can read the reporting team's CSV export

## Context
The reporting team needs to decide whether it can use the existing importer for
its weekly export.

## Dependencies and Blockers
- Ask the reporting team for an approved sample with the same columns and
  formats as the weekly export. Use that sample for the feasibility test.
- If the column definitions are available first, you can use a synthetic file
  to check how the importer handles the expected fields.

## Acceptance Criteria
- [ ] Run the importer on the approved sample. Share which rows were accepted
  or rejected, why any rows were rejected, and how to reproduce the result.
- [ ] The reporting team has enough evidence to decide whether the importer
  needs changes.

If the sample is unavailable, record who can provide it and what is needed to
resume. Keep the issue open until the approved sample has been tested.
```

#### Issue Templates (Optional)

Consider creating issue templates in `.github/ISSUE_TEMPLATE/` to standardize this structure, but the principles above are more important than rigid formatting.

#### When to Create a Separate Issue During Development

While implementing a feature, you may discover additional work that should be handled separately. Recognizing when to create a new issue helps maintain focused scope and clean task tracking.

**Create a separate issue when you discover:**

**1. Independent improvements or optimizations**

- Found while working on the current task but not required for it
- Can be implemented independently after current work completes
- Example: While implementing pagination, you notice the response payload could be optimized by removing redundant fields

**2. Bugs or issues in existing code**

- Discovered during implementation but existed before your changes
- Not caused by your current work
- Example: While adding authentication, you find an existing security vulnerability in the session handler

**3. Related features that expand scope**

- Good ideas that emerged during development
- Would significantly increase the current task's complexity
- Example: While building a search API, you realize filtering by multiple criteria would be useful, but it wasn't in the original requirements

**4. Technical debt or refactoring opportunities**

- Code improvements that would benefit the codebase
- Not strictly necessary for the current feature to work
- Example: While adding a new endpoint, you notice the existing routing logic should be refactored for better maintainability

**When NOT to create a separate issue:**

- The work is required for your current task to function correctly
- It's a bug introduced by your changes (fix it in the current branch)
- It's a trivial change (e.g., typo fixes, formatting corrections)
- It's directly part of the acceptance criteria

**Workflow for discovered tasks:**

1. **Create the new issue immediately** with context about:
   - What you discovered and where
   - Why it should be separate work
   - Link to the current issue: "Discovered while working on #42"

2. **Document the discovery in current issue comments**:
   ```markdown
   ## Discovery During Implementation

   While implementing pagination, I noticed the response payload contains
   redundant metadata fields that increase payload size by ~30%. This is
   an optimization opportunity but not required for pagination to work.

   Created #45 to track this improvement separately.
   ```

3. **Finish the current task first** before switching to the new issue
   - Stay focused on completing your original objective
   - The new issue can be prioritized and scheduled appropriately
   - Prevents scope creep and ensures current work gets completed

**Example scenario:**

You're implementing pagination (issue #42). While testing, you notice:

- Response time could be improved by adding database indexes (create #43)
- Existing sorting logic has a bug with null values (create #44)
- Response payload could be 30% smaller by removing redundant fields (create #45)

Create three new issues, document them in #42's comments, then complete the pagination work. The new issues can be prioritized and addressed in subsequent work.

---

## Level 1: Commits (Fine-Grained Changes)

Commits are individual code changes made while implementing an issue. They represent the finest granularity of work tracking.

### Commit Message Format: Conventional Commits

This project follows the [Conventional Commits](https://www.conventionalcommits.org/) specification for commit messages.

**Format:**
```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

**Types:**

- **feat**: A new feature
- **fix**: A bug fix
- **docs**: Documentation only changes
- **style**: Changes that do not affect the meaning of the code (white-space, formatting, etc)
- **refactor**: A code change that neither fixes a bug nor adds a feature
- **perf**: A code change that improves performance
- **test**: Adding missing tests or correcting existing tests
- **build**: Changes that affect the build system or external dependencies
- **ci**: Changes to CI configuration files and scripts
- **chore**: Other changes that don't modify src or test files
- **revert**: Reverts a previous commit

**Examples:**
```bash
feat: add user login endpoint
fix: correct email validation logic
docs: update API documentation with authentication examples
refactor: simplify password hashing logic
test: add unit tests for login validation
```

### Breaking Changes

Breaking changes should be indicated by:

1. `!` after the type/scope:
   ```
   feat!: remove deprecated authentication endpoint
   ```

2. Footer with `BREAKING CHANGE:`:
   ```
   feat: update authentication method

   BREAKING CHANGE: API key authentication is no longer supported,
   use OAuth2 tokens instead
   ```

### Why Conventional Commits?

- **Enables automatic semantic versioning**: Commit types determine version bumps
- **Makes history searchable**: Easy to find specific types of changes
- **Facilitates changelog generation**: Automated release notes from commit messages
- **Improves team communication**: Clear, consistent commit descriptions

### When to Commit

- Make **atomic commits**: Each commit should represent one logical change
- Reference issue numbers: Include `(#42)` in commit messages
- Commit frequently: Small, focused commits are easier to review and revert

---

## Level 2: Issues & Pull Requests (Task Tracking)

Issues track individual tasks, features, or bugs. Pull requests integrate completed work into the main codebase.

### When to Create Issues & Branches

**General principle**: Almost all changes should go through the issue + branch + PR workflow for better tracking, review, and documentation.

#### Require Issue + Branch + PR for:

- **New files** (workflows, scripts, modules, configs, documentation files)
- **Code changes** (bug fixes, refactoring, new features)
- **Dependency updates** (package.json, requirements.txt, etc.)
- **Configuration changes** (CI/CD, build configs, settings)
- **Documentation additions** (new sections, restructuring content)
- **Any change that affects functionality or behavior**

**When in doubt, create an issue and PR**. The small overhead ensures better documentation and allows for automated validation.

### Branch Naming Conventions

This project uses a structured branch naming convention to maintain clear traceability between branches and GitHub issues.

**Branch Name Format:**
```
<type>/<issue-number>-<short-description>
```

**Branch Types:**

The valid types and their descriptions are defined in `config/branch-types.json`. For the `milestone` type, see [Milestone Integration Branch](#milestone-integration-branch).

**Examples:**
```
feat/1-user-authentication
feat/23-add-search-functionality
fix/45-database-connection-error
fix/67-price-calculation-bug
docs/12-api-documentation
refactor/8-simplify-validation
test/15-integration-tests
chore/20-update-dependencies
ci/42-update-github-actions
build/15-migrate-to-vite
perf/23-optimize-database-queries
```

**Benefits:**

- **Issue Tracking**: Branch name includes issue number for immediate identification
- **Context Preservation**: Clear relationship between branch and issue across sessions
- **Automation**: GitHub automatically links branches to issues
- **Team Communication**: Team members can quickly understand branch purpose

### Development Workflow

This is the complete workflow for implementing a feature or fix:

#### 1. Create GitHub Issue

Before starting work on non-trivial changes, create a GitHub issue to document:

- What needs to be done
- Why it's needed
- Acceptance criteria
- Related context

```bash
gh issue create --title "Add user authentication" --body "Description..."
```

The issue should link to relevant project documentation (design docs, PRDs, meeting notes, etc.) from the planning phase.

Once the issue exists, add it to the project board and set its status to `Todo`. This is
bookkeeping, not a decision — see [AI Agents and the Project Board](#ai-agents-and-the-project-board).

```bash
gh project item-add <project-number> --owner <owner> --url <issue-url>
```

#### 2. Create a Worktree with Issue Number

After creating the issue (e.g., #42), create a dedicated **git worktree** for the work. Each
task gets its own isolated working directory, so multiple tasks (and multiple AI agents) can
run in parallel without switching branches in a shared checkout or colliding on uncommitted
changes.

Worktrees are created inside the repository, under a hidden `.worktrees/` directory at the
checkout root:

```bash
# Run from the main checkout root (the <repo> directory):
git worktree add .worktrees/feat-42-user-authentication \
  -b feat/42-user-authentication main
```

Then work inside that directory:

```bash
cd .worktrees/feat-42-user-authentication
```

**Why worktrees:**

- ✅ **Isolated workspace per task/agent**: each task has its own working directory and index
- ✅ **True parallel work**: no `git checkout` switching that forces one branch at a time
- ✅ **Shared history and objects**: all worktrees share one object database and set of refs (via the repository's common git dir) — no extra clones
- ✅ **Clean teardown**: remove the directory when the PR merges (see step 6)

**Why inside the repository (`.worktrees/`), not a sibling directory:**

- Sandboxed tools (e.g. Claude Code) automatically have access to the working directory and
  everything under it; a sibling directory outside the repo requires a separate permission
  grant for every operation
- The directory is hidden (dot-prefixed), so tools that scan the repo root (ripgrep, pytest,
  etc.) skip it by default and never double-count files that also exist in a worktree

**Required setup**: add `/.worktrees/` to the repository's `.gitignore`. Without it, every
worktree shows up as a pile of untracked files in the main checkout's `git status`.

**Caution**: because worktrees now live inside the repository and are gitignored, a
sufficiently forceful `git clean` from the main checkout can delete them along with any
uncommitted work in them. A single `-f` is safe: `git clean -fdx` *skips* worktrees, because
each worktree directory belongs to another working tree (git reports
`Would skip repository .worktrees/...`). Doubling the force flag is what makes it destructive:
`git clean -ffdx` removes worktree directories wholesale. Never run `git clean -ff` in the
main checkout; remove worktrees only with `git worktree remove`.

**Directory-naming rule**: the worktree directory name flattens the branch name by replacing
`/` with `-` (branch `feat/42-user-authentication` → directory `feat-42-user-authentication`).
**The branch name itself is unchanged** — it still follows `<type>/<issue-number>-<description>`
and is still validated by CI (`scripts/validate-branch-name.sh`). `git worktree` changes only
*where the working tree lives on disk*, not the branch name.

#### 3. Make Commits (Conventional Commits)

Make commits following Conventional Commits format and reference the issue number:

```bash
git commit -m "feat: add user login endpoint (#42)"
git commit -m "feat: add logout endpoint (#42)"
git commit -m "test: add authentication tests (#42)"
```

**These commits will be squashed later** - focus on clear descriptions that help during development and code review.

#### 4. Document Design Decisions

**IMPORTANT**: When you make significant design decisions or technical choices during development, document them in issue comments.

This best practice:

- Preserves knowledge and rationale for future reference
- Helps team members understand context without meetings
- Assists onboarding of new developers
- Creates an audit trail of decisions
- Improves code review quality

**What to document in issue comments:**

- **Technical specifications**: Data formats, API contracts, algorithms chosen
- **Design rationale**: Why you chose solution A over solution B
- **Constraints and limitations**: Performance requirements, memory limits, compatibility needs
- **Implementation decisions**: Library choices, architectural patterns
- **Discussion outcomes**: Summary of conversations that led to decisions

**Example issue comment:**

> **API Response Format Decision**
>
> **Background & Constraints**
> - Mobile clients have limited bandwidth (2G/3G in some regions)
> - Need to support pagination for large datasets
> - Must be backward compatible with v1 API clients
>
> **Selected Format**
>
> ```json
> {
>   "data": [...],
>   "pagination": {"page": 1, "total": 100},
>   "version": "v2"
> }
> ```
>
> **Rationale**
> - Minimal overhead: ~50 bytes vs 200+ bytes for verbose formats
> - Standard pagination pattern familiar to frontend developers
> - Version field enables gradual migration from v1
> - Rejected XML format due to 3x larger payload size

#### 5. Create Pull Request

**IMPORTANT**: Always use pull requests to merge feature branches into main (or a milestone branch if applicable). Never merge feature branches directly without a PR.

##### Push Feature Branch to Remote

First, push your feature branch to the remote repository:

```bash
git push -u origin feat/42-user-authentication
```

##### Create Pull Request

Use GitHub CLI to create a pull request:

```bash
gh pr create --base main --title "feat: add user authentication" --body "Description..."
```

Or create via GitHub web interface.

When the PR opens, move the linked issue's board item to `In Progress` — the board should
reflect that the work is underway. See [AI Agents and the Project Board](#ai-agents-and-the-project-board).

##### PR Description Requirements

Include the following in your PR description:

**Required sections:**

- **Summary**: Brief overview of what the PR implements
- **Changes**: Bulleted list of specific changes made
- **Related**: Link to issue using closing keywords

**Closing keywords** (automatically closes issue when PR is merged):
```markdown
Closes #42
Fixes #42
Resolves #42
```

**Example PR description:**
```markdown
## Summary
Implements user authentication with login and logout functionality.

## Changes
- Added authentication middleware
- Created login/logout endpoints
- Added password hashing with bcrypt
- Added unit tests (95% coverage)
- Updated API documentation

## Test Results
- ✅ All 23 unit tests passing
- ✅ Integration tests passing
- ✅ Manual testing completed

## Related
Closes #42
```

#### 6. Merge with Squash Strategy

##### Feature Branch → main (or milestone branch): Squash Merge (Required)

**Always use squash merge** when merging feature branches into main (or a milestone branch).

**Merge with the GitHub CLI (recommended):**

```bash
# Merge pull request with squash strategy
gh pr merge <PR-number> --squash --delete-branch
```

GitHub appends the PR number to the squash commit title automatically (`(#<PR-number>)`) and closes the linked issue from the closing keyword in your **PR description** (`Closes #<issue-number>`, see [PR Description Requirements](#pr-description-requirements) above). Merging via the GitHub web interface ("Squash and merge") behaves the same way — you do not need to add or verify the closing keyword in the commit message editor.

**Where the closing keyword lives**: put the closing keyword in the **PR description** — that is where this workflow standardizes it. GitHub also honors closing keywords in commits that land on the default branch, but this workflow does not rely on that, so there is no need to repeat the keyword in the squash commit body. This auto-close fires only when the PR merges into the default branch (`main`); a PR that targets a milestone branch will not close its issue until that milestone branch is merged into `main`, so close those issues manually in the meantime.

On merge, the board item moves to `Done`. Projects v2 native automation can set this
automatically (see [AI Agents and the Project Board](#ai-agents-and-the-project-board));
where it does, the AI agent verifies the board matches rather than reimplementing the sync.

##### Why Squash Merge?

Squash merge transforms multiple fine-grained development commits into one clean task-level commit:

**Development commits (feature branch):**
```
feat: add login endpoint (#42)
test: add login tests (#42)
fix: handle empty password (#42)
refactor: extract validation logic (#42)
docs: update API documentation (#42)
```

**↓ Squash merge to main**

**Clean history (main):**
```
feat: implement user authentication (#42)
```

**Benefits:**

- ✅ **Clean history**: One commit per feature/issue in main branch
- ✅ **Easy reversion**: Can revert entire feature with single commit
- ✅ **Hides implementation details**: Intermediate commits (WIP, fixes, refactoring) don't clutter main
- ✅ **Simplified git log**: Makes main history readable and meaningful
- ✅ **Better for releases**: Release automation reads directly from main's clean history
- ✅ **Preserves detail**: PR retains full commit history for reference

**Squash commit message format:**

The squash commit message should:

- Follow Conventional Commits format
- Use the PR title as the commit message
- Summarize all changes from the feature branch

By default, GitHub's squash merge sets the commit title to the PR title with the PR number appended as `(#<PR-number>)` — you don't add this yourself (and if you edit the subject during the merge, keep the suffix).

The issue number does **not** need to go in the commit itself. Put the closing keyword (`Closes #<issue-number>`) in the **PR description** instead: GitHub reads it from there to close the issue on merge and to link the PR to the issue. Together with the `(#<PR-number>)` suffix in the title, this gives full traceability — `git log` on `main` links to the PR, and the PR links to (and closes) the issue — without duplicating the issue number in the commit body.

Example squash commit:
```
feat: add user authentication (#<PR-number>)

Implemented complete user authentication system with:
- Login and logout endpoints
- Password hashing with bcrypt
- Session management
- Comprehensive unit tests (95% coverage)
```

**IMPORTANT**: Put the closing keyword (`Closes #<issue-number>`, `Fixes #<issue-number>`, or `Resolves #<issue-number>`) in the **PR description** — automatic issue closing in this workflow relies on it being there (GitHub also honors closing keywords in commits on the default branch, but this workflow keeps them out of commit bodies). Auto-close applies only when the PR merges into the default branch (`main`); feature PRs that target a milestone branch will not auto-close their issues on merge, so close those issues manually (see the milestone workflow).

##### Automatic Branch Deletion

Use the `--delete-branch` flag to automatically clean up the feature branch after merge:

```bash
gh pr merge <PR-number> --squash --delete-branch
```

This automatically:

- Deletes the remote feature branch
- Closes the linked issue

The local branch and worktree directory are **not** cleaned up automatically — see below.

The `--delete-branch` flag usually deletes the *remote* branch, though branch protection rules
or insufficient permissions can block it. The **local** branch usually
stays behind — git cannot delete a branch while it is checked out in a worktree — so it remains
until you remove the worktree (and then delete it explicitly if desired). The *worktree
directory* on disk must also be removed explicitly with `git worktree remove` afterwards (see
the complete example below).

##### Complete Merge Workflow Example

```bash
# 1. Push feature branch to remote (from inside the worktree)
git push -u origin feat/42-user-authentication

# 2. Create pull request
gh pr create --base main --title "feat: add user authentication" \
  --body "Description with 'Closes #42'"

# 3. Wait for review/approval (if applicable)

# 4. Merge with squash strategy and delete branch (PR number, not issue number)
gh pr merge <PR-number> --squash --delete-branch

# 5. Return to the main checkout root, then remove the worktree (removal can't run from
#    inside it). This cd works from any directory: the common git dir always lives in the
#    main checkout, so its parent is the main checkout root.
cd "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
git worktree remove .worktrees/feat-42-user-authentication
git worktree prune
```

After this workflow:

- ✅ Feature branch merged into main (squashed to single commit)
- ✅ Remote feature branch deleted (`--delete-branch`)
- ✅ Worktree directory removed and metadata pruned
- ✅ Issue #42 automatically closed
- ✅ Clean git history maintained

### Branch Lifecycle Summary

This is the complete recommended workflow for feature development:

#### Step-by-Step Process

**1. Create GitHub Issue**
```bash
gh issue create --title "Add user authentication" --body "..."
```
Document requirements, acceptance criteria, and context.

**2. Create Feature Worktree**
```bash
# Run from the main checkout root (the <repo> directory):
git worktree add .worktrees/feat-42-user-authentication \
  -b feat/42-user-authentication main
cd .worktrees/feat-42-user-authentication
```
Branch naming convention: `<type>/<issue-number>-<description>`. Directory name flattens `/` to
`-`. All work happens inside the worktree directory.

**3. Develop and Commit**
```bash
git commit -m "feat: add user login endpoint (#42)"
git commit -m "feat: implement password hashing (#42)"
```
Reference issue number in all commits.

**4. Document Design Decisions**
Add comments to the GitHub issue documenting:

- Technical specifications
- Design rationale
- Implementation decisions

**5. Push Feature Branch**
```bash
git push -u origin feat/42-user-authentication
```

**6. Create Pull Request**
```bash
gh pr create --base main --title "feat: add user authentication" \
  --body "Description... Closes #42"
```
Include summary, changes list, test results, and "Closes #N".

**7. Code Review (if applicable)**

- Address reviewer feedback
- Push additional commits to the same branch
- PR automatically updates

**8. Merge with Squash Strategy**
```bash
gh pr merge <PR-number> --squash --delete-branch
```
This automatically:

- Squashes all commits into one
- Merges into main
- Closes linked issue
- Deletes the *remote* feature branch (the local branch stays until the worktree is removed — see step 9)

**9. Remove the Worktree**
```bash
# You are inside the feature worktree at this point; return to the main checkout root first
# (the worktree cannot be removed from inside it). Works from any directory — the common
# git dir always lives in the main checkout:
cd "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
git worktree remove .worktrees/feat-42-user-authentication
git worktree prune
```
`--delete-branch` removes the *remote* branch; the worktree directory (and any leftover local branch) must be removed explicitly.

#### Visual Workflow

```
┌─────────────────┐
│  Create Issue   │ ← Document what needs to be done
│     (#42)       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Create Worktree │ ← git worktree add .worktrees/feat-42-...
│    + Branch     │   -b feat/42-user-authentication
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Develop & Test  │ ← Make commits inside the worktree, reference #42
│  (in worktree)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Document       │ ← Add design decisions to issue
│  Decisions      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Push & Create  │ ← Push branch, create PR
│      PR         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Review/Approve  │ ← Get feedback (optional)
│                 │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Squash Merge    │ ← gh pr merge --squash --delete-branch
│    to main      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Remove Worktree │ ← git worktree remove .worktrees/feat-42-...
│                 │   git worktree prune
└────────┬────────┘
         │
         ▼
  ✅ Issue closed
  ✅ Remote branch deleted (local branch remains until you delete it — see Clean Up After Merge)
  ✅ Worktree removed
  ✅ Clean history
```

### Best Practices

#### Keep Branches Focused

- One worktree and branch per issue
- Keep scope limited to the issue's objective
- If scope expands, split it into additional issues, each with its own branch and worktree

#### Regular Updates

- Rebase or merge from main regularly to avoid conflicts
- Keep branch up to date with base branch

#### Clean Up After Merge

The `--delete-branch` flag deletes the **remote** branch during PR merge, but the worktree
directory and the local branch remain — clean them up explicitly so stale directories and
branches don't accumulate:

```bash
# From the main checkout root (not from inside the worktree):
git worktree remove .worktrees/feat-42-user-authentication
git worktree prune
```

Once the worktree is removed, the local branch is no longer checked out and can be deleted
(optional — `--delete-branch` only cleans up the remote). Because the PR was **squash-merged**,
the branch's commits are not reachable from `main`, so `git branch -d` (safe delete) refuses it;
use `-D` after confirming the PR merged:
```bash
git branch -D feat/42-user-authentication
```

Delete the remote branch **only if `--delete-branch` was not used** at merge time:
```bash
git push origin --delete feat/42-user-authentication
```

If a worktree has uncommitted changes, `git worktree remove` refuses to delete it; pass
`--force` only when you are sure the changes are disposable.

### Finding Branch-Issue Relationships

#### From Branch Name
If you see branch `feat/42-user-authentication`:
```bash
gh issue view 42
```

#### From Issue Number
To find branches related to issue #42:
```bash
git branch -a | grep "/42-"
```

#### From Active Worktrees
To see all active worktrees and the branch checked out in each:
```bash
git worktree list
# /path/to/repo                                    abc1234 [main]
# /path/to/repo/.worktrees/feat-42-user-...        def5678 [feat/42-user-authentication]
```

#### From Current Branch
To see what issue your current branch relates to:
```bash
# Branch name shows the issue number
git branch --show-current
# Example output: feat/42-user-authentication
```

### AI Agents and the Project Board

The **decisions** a project board displays — what to build, why, in what priority — are made
by humans, outside the git workflow (see the hierarchy at the top of this document). The
**bookkeeping** that keeps the board matching reality is delegated to an AI agent.

**Governing principle:**

> The GitHub Projects (v2) board is a *projection* of git/issue state, not an independent
> record. The AI agent keeps the projection consistent with reality; humans own the
> decisions the projection displays.

A board maintained by hand becomes a parallel ledger that drifts from the actual state of
issues, PRs, and code. Reconciling that drift is repetitive, mechanical work — which is
exactly why it belongs to an AI agent, and why letting it consume human attention makes
"managing the board" feel like the job instead of a byproduct of doing the work.

**What the AI agent does (bookkeeping):**

- ✅ Add new issues to the board and set status `Todo` (create-issue step)
- ✅ Move an item to `In Progress` when its PR opens, and to `Done` when its PR merges
- ✅ Detect and report inconsistencies: issues missing from the board, closed issues not
  marked `Done`, board items whose status contradicts their issue/PR state
- ✅ Explain every change it makes, because the board is shared, outward-facing state

**What humans decide (the AI agent does not):**

- ❌ What to build and why — priority, scope, sequencing
- ❌ Field values that encode judgment: `Priority`, `Size`, `Iteration`

The AI agent may *suggest* these values, but a human confirms them.

**Boundary with Projects v2 native automation:**

GitHub Projects v2 has built-in workflows that already auto-add items and set status on PR
merge/close. Use them for the trivial mechanical syncs; the AI agent does not reimplement
what the platform does for free. The agent's value is the judgment-adjacent bookkeeping the
built-in workflows cannot do: cross-checking board status against actual issue/PR state,
surfacing drift, and reporting what changed and why.

> **Note:** Periodic board sweeps (scheduled stale-item detection and progress reports) are
> out of scope for this workflow, which updates the board as part of the existing PR/commit
> steps above.

---

<a id="level-3-milestones-grouping--progress-tracking"></a>

## Level 3: Milestones (Grouping, Progress Tracking)

Milestones group related issues around time-bound goals like releases, sprints, or major features. They provide progress tracking and deadline management for coordinated work.

```
🎯 Milestones (Time-bound goals)
  ↓ broken down into
📝 Issues (Individual tasks)
  ↓ implemented through
💻 Commits (Code changes)
  ↓ released as
📦 Versions (Deliverables)
```

**Purpose:**

- Group issues by goal (release, sprint, feature)
- Track progress (completion percentage)
- Set deadlines and communicate priorities
- Provide single view of related work

**Milestone Types:**

- **Release-based**: "Authentication System Release", "Mobile Support Release"
- **Sprint-based**: "Dashboard Features (Sprint 12)", "API Improvements (Q1 Sprint 3)"
- **Feature-based**: "User Authentication", "Payment Integration"
- **Time-based**: "Customer Dashboard (Q1 2025)", "Mobile Enhancements (January 2025)"

### When to Create Milestones

**Create a milestone when:**

- ✅ Planning a release with multiple features
- ✅ Starting a sprint that needs progress tracking
- ✅ Building a major feature requiring multiple issues
- ✅ Setting time-bound goals (quarterly, monthly)

**Don't create a milestone when:**

- ❌ Work fits in one issue
- ❌ Grouping by theme without deadline
- ❌ Tracking workflow stages (use GitHub Projects instead)

### Milestone Workflow

**Planning:**

1. Create milestone: `gh milestone create "User Authentication" --due-date 2025-02-15 --description "..."`
2. Define scope in description (goal, timeline, success criteria)
3. Break down into issues (features, bugs, docs, tests)
4. Assign issues: `gh issue edit 42 --milestone "User Authentication"`

**Execution:**

- Monitor progress: `gh milestone view "User Authentication"`
- Adjust scope if needed:
  - Remove low-priority issues: `gh issue edit 50 --milestone ""`
  - Extend deadline: `gh milestone edit "User Authentication" --due-date 2025-02-22`
- Document blockers and risks in milestone description

**Completion:**

1. Verify all issues closed: `gh issue list --milestone "User Authentication" --state open`
2. Close milestone: `gh milestone close "User Authentication"`
3. Create release if applicable (see [Release Process](#level-4-releases-version-packaging))
4. Conduct retrospective (what worked, what didn't, metrics)

**Integration with git workflow:**
```
🎯 Milestone: User Authentication
  ├─ 📝 Issue #42 → 💻 Commits → Merged to main
  ├─ 📝 Issue #45 → 💻 Commits → Merged to main
  └─ 📝 Issue #47 → 💻 Commits → Merged to main
  ↓ All issues closed
📦 Release v1.2.0 (tagged from main)
```

**When to close vs. extend:**

**Close when:**

- ✅ All issues complete or moved elsewhere
- ✅ Deadline passed and work is done
- ✅ Milestone no longer relevant (document why)

**Extend when:**

- 🔄 Minor delay (1-2 issues taking longer, <1 week extension)
- 🔄 Critical late-discovery bugs that block release

**Don't extend when:**

- ❌ Repeatedly slipping (close, retrospect, replan)
- ❌ Major scope changes (move new work to next milestone)
- ❌ Unclear blockers (close, reassess priorities)

**Rule:** Limit to one extension per milestone. Second extension = close and replan.

### Milestone Content

#### Naming Conventions

**Format:** `[Descriptive Goal/Feature Name]` or `[Descriptive Goal/Feature Name] ([Time Period])`

**Examples:**

- Feature-based: "User Authentication System", "Payment Integration"
- With time period: "Customer Dashboard (Q1 2025)", "API Redesign (Sprint 12)"
- Release: "Authentication System Release", "Mobile App Launch Release"

**Rules:**

- ✅ Always include descriptive goal/feature name
- ✅ Keep concise (<50 characters)
- ✅ Be specific: "Mobile App Support" not "Mobile"
- ❌ Don't use only time periods: ~~"Sprint 12"~~, ~~"Q1 2025"~~
- ❌ Don't use version numbers: ~~"v1.2.0"~~ (conflicts with release automation)
- ❌ Don't use vague names: "Upcoming", "Next", "Future"

#### Description Template

Include these essential elements in milestone descriptions:

**1. Goal** - What will be achieved and why it matters

**2. Scope**

- Included: What's in this milestone
- Out of scope: What's explicitly excluded (and which future milestone will handle it)

**3. Timeline**

- Start/end dates
- Key milestones (code freeze, testing, deployment)

**4. Success Criteria**

- Completion checklist (issues closed, tests passing, docs complete)
- Quality metrics (bugs, performance, coverage)
- Delivery requirements (deployment, release notes)

**5. Dependencies & Risks**

- External dependencies (teams, infrastructure, services)
- Technical dependencies
- Risks with impact and mitigation strategies

**Example:**
```markdown
## Goal
Deliver user authentication for Q1 launch. Enables secure user accounts and paid features.

## Scope
**Included:** User registration, login/logout, password reset, session management
**Out of scope:** OAuth (OAuth Integration milestone), 2FA (2FA milestone)

## Timeline
- Start: Jan 15, Code freeze: Feb 10, Release: Feb 15

## Success Criteria
- [ ] All 12 issues closed, ≥90% test coverage
- [ ] Zero P0/P1 bugs, p95 < 200ms
- [ ] Production deployed, docs published

## Dependencies
- Redis cluster (DevOps, Jan 20)
- SendGrid setup (Marketing, Jan 25)

## Risks
⚠️ **HIGH:** Email provider delay → Mitigation: Use mock service, deploy separately
```

#### Due Dates

**Always set for:** Release, sprint, time-based milestones
**Optional for:** Long-running features, exploratory work

**Calculation:** Estimated effort + 15-20% buffer + external dependencies
**Best practices:** Review 1 week before due date; if missed twice, close and replan

#### Metadata

**Issue label:** Label each issue with its Conventional Commits type. The allowed types are the `changelog-sections` entries in [`release-please-config.json`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/release-please-config.json).

**Owner:** Assign one person for progress tracking, status updates, scope decisions

**Related resources:** Link to project boards, design docs, related milestones in description

### Creating Issues for Milestones

#### Breaking Down Goals

1. **Identify major components** (e.g., for "User Authentication": registration, login, password management, session handling, security, testing, docs)
2. **Create specific issues** for each component
3. **Right-size issues**: 1-3 days of work (see [Issue Creation Principles](#issue-creation-principles) for detailed sizing guidelines)

#### Issue Requirements

Follow [Issue Creation Principles](#issue-creation-principles) for detailed guidelines on creating well-structured issues, including clear titles, detailed descriptions, proper labels, and right-sizing.

#### Managing Dependencies

**Dependency types:**

- **Sequential**: B waits for A (e.g., registration endpoint needs email system)
- **Parallel**: Can work simultaneously (e.g., backend API + frontend UI)
- **Integration**: Both needed together (e.g., API + UI for testing)

**Document in issue descriptions:**
```markdown
## Dependencies
**Blocks:** #45, #56
**Blocked by:** #43 (must complete first)
**Related:** #44, #52
```

**Phase work in milestone description:**
```markdown
## Work Phases
### Phase 1: Foundation (Jan 15-20)
- #43: Email system, #52: Password hashing, #50: Sessions

### Phase 2: Core API (Jan 21-27)
- #42: Registration, #45: Login

### Phase 3: Testing & Docs (Jan 28-Feb 3)
- #55: Tests, #58: Documentation
```

**Handling blocked issues:**

- Document blocker and estimated unblock date
- Work on parallel unblocked issues

### Workflow Integration

Milestones sit between project planning and issues, providing time-bound grouping:

```
📋 Project Planning → 🎯 Milestones → 📝 Issues → 💻 Commits → 📦 Releases
```

**Complete flow example:**

```
Project Planning: Q1 goal includes authentication

Milestone: User Authentication (Due: Feb 15, 2025)
├─ Issue #42: Registration endpoint
│  ├─ Branch: feat/42-user-registration
│  ├─ Commits: feat: add registration (#42), test: add tests (#42)
│  └─ PR #42: Squash merged to main
│
├─ Issue #45: Login endpoint
│  ├─ Branch: feat/45-user-login
│  ├─ Commits: feat: add login (#45), test: add tests (#45)
│  └─ PR #45: Squash merged to main
│
└─ ... (more issues)

All issues closed → Milestone 100%
├─ Close milestone: gh milestone close "User Authentication"
├─ Tag: v1.2.0 (created by Release Please after merging its release PR)
└─ Release created

Result: ✅ Milestone achieved, release shipped
```

**Scope adjustment pattern:**

When running behind schedule:

1. Identify must-have vs. nice-to-have issues
2. Move low-priority issues to future milestones: `gh issue edit 56 --milestone "OAuth Integration"`
3. Focus on core features
4. Document deferred work in retrospective

### Milestone Integration Branch

When milestone issues are **sequentially dependent** — later PRs build directly on changes from earlier ones — create a `milestone/` git branch to serve as the shared target for all feature branches in that milestone.

#### When to Use

**Use a milestone integration branch when:**

- Issues have sequential dependencies (PR B requires merged changes from PR A to compile or test correctly)
- The milestone represents a large, coherent change worth reviewing holistically before landing in `main`
- Keeping individual PRs targeted at `main` would create conflicts or require repeated rebasing

**Skip it when:**

- All issues are independently releasable against `main`
- Issues affect unrelated parts of the codebase with no cross-dependencies

#### Naming

```
milestone/<number>-<descriptive-name>
```

Follow the same `<type>/<number>-<description>` convention as feature branches. The milestone number provides direct traceability — `gh milestone view <number>` — just as the issue number does for feature branches.

**Examples:**
```
milestone/3-flatten-module-hierarchy
milestone/12-user-authentication
milestone/7-v2-api-redesign
```

#### Lifecycle

**1. Create from `main` at the start of the milestone:**

The milestone integration branch is a **long-lived shared integration branch**, not a per-task
workspace — create it as an ordinary branch in the main checkout, not as a worktree:
```bash
git checkout main
git checkout -b milestone/<number>-<name>
git push -u origin milestone/<number>-<name>
```

**2. Feature branches target the milestone branch, not `main`:**

Each feature branch still gets its own worktree; it just branches from the milestone branch and
its PR targets the milestone branch:
```bash
# Run from the main checkout root (the <repo> directory):
git worktree add .worktrees/refactor-157-flatten-processors-base \
  -b refactor/157-flatten-processors-base \
  milestone/<number>-<name>
cd .worktrees/refactor-157-flatten-processors-base
# ... develop and commit ...
gh pr create --base milestone/<number>-<name> --title "refactor: ..."
```
(`git worktree add <path> -b <new-branch> <start-point>` creates `<new-branch>` from the
milestone branch as the worktree's start point.)

**3. Merge each feature PR into the milestone branch (squash merge):**
```bash
gh pr merge <PR-number> --squash --delete-branch
```

**4. When all milestone issues are resolved, open a PR to `main` (merge commit):**
```bash
gh pr create --base main --head milestone/<number>-<name> \
  --title "chore: integrate the module hierarchy milestone" \
  --body "Closes #<milestone-tracking-issue>"

gh pr merge <PR-number> --merge --delete-branch
```

Use **merge commit** (not squash) so that each per-task squashed commit on the milestone branch is preserved in `main`'s history, instead of squashing the entire milestone into a single commit.

#### Visual Workflow

```
main
└── milestone/3-flatten-module-hierarchy
      ├── refactor/157-flatten-processors-base ──squash──► milestone branch
      ├── refactor/159-flatten-processors-vggt ──squash──► milestone branch
      └── refactor/161-split-hpe-processor     ──squash──► milestone branch
                                                                  │
                                                           merge commit
                                                                  ▼
                                                                main
```

#### Keeping In-Progress Branches Up to Date

After each feature PR merges into the milestone branch, update any in-progress feature branches to avoid divergence. Because each feature branch lives in its own worktree, switch into that worktree's directory instead of checking the branch out:

```bash
# From the main checkout root, switch into the in-progress feature's worktree:
cd .worktrees/refactor-159-flatten-processors-vggt
git merge milestone/3-flatten-module-hierarchy
```

---

### Quick Reference

**Common commands:**
```bash
# Create
gh milestone create "User Authentication" --due-date 2025-02-15

# Assign issue
gh issue create --title "..." --milestone "User Authentication"
gh issue edit 42 --milestone "User Authentication"

# Monitor
gh milestone view "User Authentication"
gh issue list --milestone "User Authentication"

# Adjust
gh issue edit 50 --milestone ""  # Remove from milestone
gh milestone edit "User Authentication" --due-date 2025-02-22  # Extend deadline

# Complete
gh milestone close "User Authentication"
```

**Best practices:**

- Name with descriptive goals, not just time periods
- Include goal, scope, timeline, success criteria, dependencies in description
- Break into 1-3 day issues
- Document dependencies and phase work
- Review 1 week before due date
- Limit to one deadline extension
- Conduct retrospectives

---

## Level 4: Releases (Version Packaging)

Releases package multiple completed tasks into versioned software for users.

### Semantic Versioning

This project follows [Semantic Versioning 2.0.0](https://semver.org/).

**Version Format:**
```
MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]
```

**Version Increment Rules:**

Given a version number MAJOR.MINOR.PATCH:

1. **MAJOR**: Increment when you make incompatible API changes or breaking changes
2. **MINOR**: Increment when you add functionality in a backward compatible manner
3. **PATCH**: Increment when you make backward compatible bug fixes

**Pre-release Versions:**

Pre-release versions are denoted by appending a hyphen and identifiers:

- `1.0.0-alpha`: Alpha release (early testing)
- `1.0.0-beta`: Beta release (feature complete, testing)
- `1.0.0-rc.1`: Release candidate

**Examples:**

- `1.0.0` - First stable release
- `1.1.0` - Added new features (backward compatible)
- `1.1.1` - Bug fixes only
- `2.0.0` - Breaking changes introduced
- `1.0.0-alpha` - Alpha version before 1.0.0
- `1.0.0-beta.1` - First beta version
- `1.0.0-rc.1` - First release candidate

### Mapping Tasks to Versions

The squashed task commits in main (from merged PRs) determine version bumps:

**Commit types that trigger version bumps:**

- `feat:` → **MINOR** version bump (e.g., 1.0.0 → 1.1.0) - New features
- `fix:` → **PATCH** version bump (e.g., 1.0.0 → 1.0.1) - Bug fixes
- `perf:` → **PATCH** version bump (e.g., 1.0.0 → 1.0.1) - Performance improvements
- `feat!:` or `BREAKING CHANGE:` → **MAJOR** version bump (e.g., 1.0.0 → 2.0.0) - Breaking changes

**Commit types that do NOT trigger version bumps:**

- `refactor:` - Code changes that neither fix bugs nor add features
- `docs:` - Documentation only changes
- `test:` - Adding or updating tests
- `chore:` - Maintenance tasks (dependencies, tooling, etc.)
- `build:` - Build system changes
- `ci:` - CI configuration changes
- `style:` - Code formatting changes
- `revert:` - Reverting previous commits

These non-bumping types are still valid and will appear in changelogs, but they don't increment the version number.

**Example:**

Main branch contains:
```
feat: implement user authentication (#42)
feat: add password reset (#45)
fix: correct email validation (#47)
```

Since there are `feat:` commits (new features), this becomes a **MINOR** version bump:
`1.0.0` → `1.1.0`

### Release Process

Releases are cut directly from `main`. Since feature branches merge to `main` via squash merge, `main` already contains a clean task-level history ready for release. Release Please reads commit history from `main` to determine the next version and generate changelogs automatically.

See [Setting Up Automated Releases](./setup-validation.md) for configuration instructions.

---

## Complete Workflow Example

This example shows how all four levels work together:

### Project Planning Phase (Outside git)

Team planning meeting decides: "We need user authentication for Q1 release"

Documented in:

- Product roadmap: Q1 2025 milestone
- Design doc: Authentication system architecture
- Sprint board: Added to current sprint

**↓ Create trackable issue**

### Task Level: Issue #42

Created GitHub issue: "Implement user authentication"

Issue content:
```markdown
## Objective
Implement user login and logout functionality

## Acceptance Criteria
- [ ] Users can log in with email and password
- [ ] Users can log out
- [ ] Sessions persist for 24 hours
- [ ] Password hashing with bcrypt
- [ ] Unit test coverage ≥90%

## Related
- Design doc: [Authentication Architecture](link)
- Milestone: Q1 2025
```

**Branch created:** `feat/42-user-authentication`

**Development commits:**
```
feat: add login endpoint (#42)
feat: add logout endpoint (#42)
test: add authentication tests (#42)
fix: handle empty password edge case (#42)
refactor: extract validation logic (#42)
docs: update API documentation (#42)
```

**Design decision documented in issue comment:**
```markdown
## Password Hashing Decision

Selected bcrypt with cost factor 12:
- Industry standard for password security
- Adjustable cost factor for future-proofing
- Better than SHA-256 due to intentional slowness
```

**↓ PR #42 created, reviewed, squash merged**

**Result in main:**
```
feat: implement user authentication (#42)

Implemented complete authentication system with:
- Login and logout endpoints
- Password hashing with bcrypt (cost factor 12)
- Session management with 24-hour expiry
- Comprehensive unit tests (95% coverage)

Closes #42
```

### Release Level: v1.1.0

Multiple tasks completed in main:
```
feat: implement user authentication (#42)
feat: add password reset (#45)
feat: add email verification (#50)
fix: correct email validation bug (#47)
fix: session timeout handling (#52)
```

**Analysis:**

- Multiple `feat:` commits → MINOR version bump
- No breaking changes → Keep MAJOR version same
- Current version: `1.0.0`
- New version: `1.1.0`

**Tagged release: v1.1.0**

Release notes generated from commits:
```markdown
## v1.1.0 - 2025-01-15

### New Features
- User authentication with login/logout (#42)
- Password reset functionality (#45)
- Email verification system (#50)

### Bug Fixes
- Correct email validation logic (#47)
- Fix session timeout handling (#52)

### Upgrade Notes
No breaking changes. Compatible with v1.0.x.
```

---

## Summary

This git workflow provides structure at four levels:

**Level 1: Commits** - Fine-grained development changes using Conventional Commits

**Level 2: Issues & PRs** - Task-level tracking with squash merge to create clean history

**Level 3: Milestones** - Grouping and progress tracking for time-bound goals

**Level 4: Releases** - Version packaging using Semantic Versioning

**Key principles:**

- ✅ Conventional Commits enable semantic versioning
- ✅ Squash merge creates clean task-level history
- ✅ Issues track work from project decisions to completion
- ✅ Semantic versioning communicates impact to users
- ✅ Each level serves a specific purpose in the development hierarchy
