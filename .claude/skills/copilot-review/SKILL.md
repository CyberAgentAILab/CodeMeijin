---
name: copilot-review
description: Request a GitHub Copilot review on a PR, wait for it, triage every comment by importance — inline threads and the "Previously missed" findings in the review body — fix the valid ones in a dedicated worktree, reply to and resolve threads, and re-request review until no new actionable comments remain (max 3 iterations). Use when asked to handle, address, or babysit Copilot review comments on a pull request.
argument-hint: [PR number]
---

# Copilot Review: request → triage → fix → reply → loop

Handle every Copilot review comment on the given PR. The contract: comments
that are valid and get fixed receive a reply **and** thread resolution;
false positives receive a reasoned reply but the thread stays **open** so the
author makes the final call. Never resolve a thread you did not fix.

Copilot reports findings in two places, and the skill handles both:

- **Inline review threads** — one thread per finding (Step 4).
- **Body findings** — the "Previously missed" section of the review body,
  for code the PR did not change since the last review. These findings
  have no thread, so the skill answers them in one PR conversation comment
  instead (Steps 4b, 8).

Every other review-body section needs no action: "N open findings" links
to the inline threads, "resolved since last review" lists closed threads,
and "What changed in this PR" is a summary.

## Step 1 — Validate the PR

- If no argument was given, or `$ARGUMENTS` is not a number, report that a PR
  number is required and stop.
- Load the PR context:

  ```bash
  REPO=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
  gh pr view $ARGUMENTS --json number,state,isDraft,headRefName,isCrossRepository
  ```

- `state` is `MERGED` or `CLOSED` → report and stop; there is nothing to fix.
- `isCrossRepository` is `true` (fork PR) → pushing to the contributor's
  branch is not reliable. Degrade to **triage + reply only**: run Steps 2,
  4, 4b, 5 and the reply half of Step 8 — reply to every triaged thread and
  body finding with the outcome and a suggested patch where applicable — but skip the
  worktree (Step 3), fixes (Steps 6–7), thread resolution, and the
  re-request loop (Step 9).

## Step 2 — Ensure a Copilot review exists

Copilot's review bot appears under three names depending on the API surface:
`copilot-pull-request-reviewer[bot]` in REST review rows,
`copilot-pull-request-reviewer` (no suffix) in GraphQL, and `Copilot` in the
pending-request list (`reviewRequests`).

Check for a delivered review and for a pending request:

```bash
gh api "repos/$REPO/pulls/$ARGUMENTS/reviews?per_page=100" \
  --jq '[.[] | select(.user.login == "copilot-pull-request-reviewer[bot]")
             | select(.submitted_at != null)] | max_by(.submitted_at).submitted_at'
gh pr view $ARGUMENTS --json reviewRequests --jq '.reviewRequests[].login'
```

(A pending Copilot request shows up as `Copilot` in the second command.
Do not combine `--paginate` with `--jq` here: the filter runs once per page,
so aggregates like `max_by` or `length` would be computed per page. A single
`per_page=100` request covers any realistic review count.)

Decide by the two results:

- A delivered Copilot review exists → proceed to Step 3.
- No delivered review, but a request is already pending (`Copilot` appears
  in the second command) → skip the POST below, set `REQUESTED_AT=""` so
  any delivered review counts as arrival, and go straight to polling.
- Neither → record the request time and request a review:

```bash
REQUESTED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
gh api --method POST "repos/$REPO/pulls/$ARGUMENTS/requested_reviewers" \
  -f 'reviewers[]=copilot-pull-request-reviewer[bot]'
```

If that returns 422, retry with `-f 'reviewers[]=Copilot'`. If both fail,
Copilot code review is not enabled for this repository — stop and tell the
user to request the review from the PR page manually.

Then poll until the review arrives. Copilot posts a review even when it has
zero comments, so arrival means a new review row — not new threads:

```bash
gh api "repos/$REPO/pulls/$ARGUMENTS/reviews?per_page=100" \
  --jq "[.[] | select(.user.login == \"copilot-pull-request-reviewer[bot]\"
                      and .submitted_at > \"$REQUESTED_AT\")] | length"
```

Poll every 30 seconds with a 10-minute cap, as a background loop so the
session is not blocked. On timeout: report that the review never arrived,
leave everything untouched, and suggest re-running the skill later.

## Step 3 — Set up a worktree on the PR branch

Follow the worktree conventions in [docs/git/workflow.md](../../../docs/git/workflow.md):
worktrees live under `.worktrees/` at the repository root, and the worktree directory
flattens `/` in the branch name to `-`.

```bash
BRANCH=$(gh pr view $ARGUMENTS --json headRefName --jq .headRefName)
# Anchor to the main checkout root via the common git dir: --show-toplevel would
# resolve to the current worktree's root when the skill runs inside a worktree,
# nesting .worktrees/ one level deeper on every run.
MAIN_CHECKOUT="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
WORKTREE_DIR="${MAIN_CHECKOUT}/.worktrees/${BRANCH//\//-}"
git fetch origin "$BRANCH"
EXISTING=$(git worktree list --porcelain \
  | grep -B2 "^branch refs/heads/$BRANCH$" | grep '^worktree ' | cut -d' ' -f2-)
if [ -n "$EXISTING" ]; then
  WORKTREE_DIR="$EXISTING"    # branch already checked out — reuse
else
  git worktree add "$WORKTREE_DIR" "$BRANCH" 2>/dev/null \
    || git worktree add "$WORKTREE_DIR" -b "$BRANCH" "origin/$BRANCH"
fi
git -C "$WORKTREE_DIR" pull --ff-only origin "$BRANCH"
```

- When the branch was already checked out in another worktree (the
  `$EXISTING` case), reuse that directory and do not remove it in Step 10.
- If `pull --ff-only` fails, the branch was force-pushed or has diverged —
  stop and report rather than rebasing silently.

All edits happen inside `$WORKTREE_DIR`; never touch the main checkout.

## Step 4 — Fetch actionable threads

```bash
gh api graphql \
  -f query='query($owner:String!,$repo:String!,$number:Int!,$cursor:String){
    repository(owner:$owner,name:$repo){
      pullRequest(number:$number){
        reviewThreads(first:100,after:$cursor){
          pageInfo{hasNextPage endCursor}
          nodes{id isResolved isOutdated path line
            firstComment: comments(first:1){
              nodes{author{login} body createdAt databaseId}}
            recentComments: comments(last:50){
              nodes{author{login} body createdAt}}}}}}}' \
  -f owner="${REPO%/*}" -f repo="${REPO#*/}" -F number=$ARGUMENTS
```

`$cursor` is null on the first call (omit it). While `hasNextPage` is true,
rerun with `-f cursor=<endCursor>` and concatenate the `nodes` arrays.

A thread is **actionable** when all of:

- `isResolved` is `false`,
- the `firstComment` author is `copilot-pull-request-reviewer` (the thread
  was opened by Copilot),
- no human reply in `recentComments` already settles it (a human "won't
  fix" or "done" reply means the thread belongs to that conversation, not
  to this skill).

`firstComment` identifies the thread; `recentComments` (the newest 50) is
the source for settled-by-human detection here and for the latest Copilot
`createdAt` used in Step 9. The two aliases stay correct even on threads
longer than one page.

Keep `isOutdated` threads in scope on the first pass — the code may still
contain the issue even though the diff anchor moved.

## Step 4b — Fetch body findings

Read the "Previously missed" section of the **latest** delivered Copilot
review only. Copilot repeats an unfixed body finding in every later review,
sometimes with a new title, so the latest review is the current list.

```bash
gh api "repos/$REPO/pulls/$ARGUMENTS/reviews?per_page=100" --jq '
  [.[] | select(.user.login == "copilot-pull-request-reviewer[bot]")
       | select(.submitted_at != null)] | max_by(.submitted_at)
  | {review_id: .id, commit_id} + (.body | gsub("\u200b"; "")
  | {expected: ((capture("Previously missed \\((?<n>[0-9]+)\\)").n // "0") | tonumber),
     findings: [(split("Previously missed (")[1] // "")
       | scan("alt=\"([^\"]+)\"[^>]*></picture> ([^<]+)</summary>\\s*`([^`]+)`\\s*([\\s\\S]*?)\\s*</details>")
       | {severity: .[0], title: .[1], location: .[2], detail: .[3]}]})'
```

- `review_id` goes into the Step 8 comment. `commit_id` is the commit
  Copilot reviewed; Step 5 compares it with the PR head.
- `gsub("\u200b"; "")` removes the zero-width spaces that Copilot puts after
  each `/` in a path. Without it, `location` does not match a real file path.
- `gh --jq` runs gojq, which has no `s` regex flag. `[\s\S]*?` matches the
  multi-line `detail` text instead of `.*?`.
- If `findings | length` differs from `expected`, Copilot changed the body
  format. Stop and report the raw section to the user rather than handling
  only part of the list.

Read the whole PR conversation before triage:

```bash
gh api --paginate "repos/$REPO/issues/$ARGUMENTS/comments?per_page=100" \
  --jq '.[] | {author: .user.login, created_at, body,
               marked: (.body | startswith("<!-- copilot-review:body-findings -->"))}'
```

`--paginate` is safe here: the filter reads each comment on its own and
computes no aggregate, so running it once per page gives the same result.

A body finding is **actionable** unless a comment in the conversation
already answers the same issue at the same path: a `marked` comment (this
skill's earlier answer) or a comment by a human. Match by issue and path, not by title or line: Copilot rewords titles
and the line moves when the file changes.

If zero threads and zero body findings are actionable, clean up the
worktree (Step 10) and report a clean PR (Step 11).

## Step 5 — Triage each comment

Classify every actionable thread and body finding into exactly one bucket, using the
violation checklist in
[.claude/rules/quality-checklist.md](../../rules/quality-checklist.md) as the
rubric for code comments:

| Class | Definition | Action |
|-------|------------|--------|
| real-bug | Behavior is wrong: logic error, crash, wrong output, broken doc example | Fix |
| guideline-violation | Matches a checklist trigger — cite the SMELL ID | Fix per the checklist's Fix column and the [transformation page](../../../docs/transformations/README.md) it links |
| valid-minor | Correct observation, low stakes: naming, docstring wording, consistency | Fix if mechanical |
| false-positive / won't-fix | The comment is wrong, or its fix conflicts with repo guidelines or the PR's intent | Reply with reasoning; do **not** resolve; leave open for the user |

Check every finding against the code at the PR head, not only the code
Copilot reviewed. Commits pushed after the review may already fix it:

```bash
# pull/<n>/head exists on the base repository for fork PRs too, so this
# check works in fork mode, where Step 3 creates no worktree.
git fetch origin "pull/$ARGUMENTS/head"
HEAD_SHA=$(git rev-parse FETCH_HEAD)
git diff <commit_id> "$HEAD_SHA" -- <path>
```

When the head already fixes a finding, make no change and answer it as
`already fixed in <short-sha>`. For a thread, reply and resolve it as a
fixed thread in Step 8.

Escalation rule: apply a fix directly only when it is mechanical with one
obviously correct resolution. When a comment admits **two defensible
resolutions**, or touches **rule semantics** (smell trigger boundaries,
checker behavior, guideline wording), stop and ask the user with
AskUserQuestion, presenting the concrete options, before editing. Never
silently pick a side on rule semantics.

## Step 6 — Fix and verify

Apply fixes in the worktree, then verify scoped to what changed:

```bash
cd "$WORKTREE_DIR"
CHANGED_PY=$(git diff --name-only --diff-filter=d -- '*.py')
CHANGED_DOCS=$(git diff --name-only --diff-filter=d -- ':(glob)docs/**/*.md')
if [ -n "$CHANGED_PY" ]; then
  echo "$CHANGED_PY" | xargs uv run check-quality --format json
  uv run pytest
fi
if [ -n "$CHANGED_DOCS" ]; then
  echo "$CHANGED_DOCS" | xargs uv run pytest --codeblocks
fi
```

- Markdown changes under `docs/` run pytest-codeblocks (`--codeblocks`
  executes fenced code blocks in markdown), matching the Verify Code
  Examples workflow. Markdown elsewhere (e.g. `.claude/`)
  is excluded, as in CI: those files start with YAML frontmatter, which is
  incompatible with the line-1 `<!--pytest-codeblocks:skipfile-->` opt-out.
- A fix must not introduce a new checker violation; re-run until clean.
- A test failure means a fix changed behavior — repair the fix, not the test.

## Step 7 — Commit and push

One conventional commit per iteration (the PR is squash-merged anyway).
Pick the type by the strongest change in the batch: `fix:` if any fix
corrects behavior, `docs:` if all fixes are documentation-only, `refactor:`
if all are structural. Reference the issue number from the branch name, and
list one bullet per fixed comment (`path:line — what changed`) in the body.
Stage the changed files explicitly rather than `git add -A`, so stray files
in the worktree (editor artifacts, generated output) can never ride along.

```bash
git add <each file you changed>
git commit -m "fix: address Copilot review feedback (#<issue>)" -m "<bullets>"
git push
PUSHED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)
```

`PUSHED_AT` is the watermark for the next polling round.

## Step 8 — Reply to and resolve threads

For each **fixed** thread — reply, then resolve (both work even when the
push made the thread `isOutdated`):

```bash
gh api graphql \
  -f query='mutation($threadId:ID!,$body:String!){
    addPullRequestReviewThreadReply(
      input:{pullRequestReviewThreadId:$threadId,body:$body}){comment{url}}}' \
  -f threadId=<THREAD_ID> -f body='Fixed in <short-sha>: <what was done>.'

gh api graphql \
  -f query='mutation($threadId:ID!){
    resolveReviewThread(input:{threadId:$threadId}){thread{isResolved}}}' \
  -f threadId=<THREAD_ID>
```

For each **false-positive / won't-fix** thread: post the reply mutation only,
citing the guideline or SMELL definition that contradicts the comment.
Do not resolve.

For **body findings**: post one PR conversation comment per iteration that
lists every body finding triaged in this iteration. Start it with the
marker line, so Step 4b of a later iteration or a later run can find it:

```bash
gh pr comment $ARGUMENTS --body-file - <<'BODY'
<!-- copilot-review:body-findings -->
Answers to the "Previously missed" findings in Copilot review <review_id>:

- `CLAUDE.md:20` — Record answers without requiring a reason: fixed in <short-sha>, <what was done>.
- `.claude/settings.json:12` — Remove the hook timeout: not changing. <reasoning, citing the guideline or SMELL definition>.
BODY
```

A body finding has no thread to resolve. A fixed finding drops out of the
next Copilot review; a won't-fix finding stays for the author to decide.

## Step 9 — Re-request review and loop

Re-request with the same POST as Step 2 (re-requesting from a reviewer who
already reviewed is the re-review mechanism), poll with
`submitted_at > $PUSHED_AT`, then re-run Step 4.

- New-iteration scope: unresolved Copilot threads whose latest Copilot
  comment has `createdAt > $PUSHED_AT`. Threads whose newest Copilot comment
  predates the push are the deliberately-open false positives — do not
  re-triage them.
- Re-run Step 4b on the new review as well. A body finding that this run
  already answered as won't-fix comes back in every review; Step 4b's
  marker-comment check keeps it out of scope.
- Exit the loop when an iteration produces zero new actionable comments,
  when every new comment is a false positive (reply, leave open, exit), or
  after **3 iterations** (report leftovers as "not addressed — iteration
  cap").
- A polling timeout in a later iteration exits the loop and reports; fixes
  already pushed are safe.

## Step 10 — Clean up the worktree

From the main checkout (removal cannot run from inside the worktree):

```bash
git worktree remove "$WORKTREE_DIR"
git worktree prune
```

- Uncommitted leftovers make `git worktree remove` refuse — ask the user
  before using `--force`, never force silently.
- Do not delete the local branch: the PR is still open.
- Skip removal for a worktree this run did not create (Step 3 reuse case).

## Step 11 — Report

Summarize with this table, one row per Copilot comment, body findings included:

```
| # | Comment (path:line — summary) | Classification | Action taken | Thread status |
```

For a body finding, write `body finding` in the Thread status column.

Plus: iterations used, commits pushed (sha + subject), verification results
(`check-quality` / `pytest`), threads intentionally left open for the user,
and anything skipped (iteration cap, polling timeout, fork mode).

## Edge cases

- **PR merged or closed** → stop at Step 1.
- **Fork PR** → triage + reply-only mode (Step 1).
- **Copilot not enabled** → both reviewer logins return 422 → stop with
  manual-request instructions (Step 2).
- **Review with zero comments** → arrival is detected by the new review row;
  report the PR as clean when the body has no "Previously missed" section
  either (Steps 2, 4, 4b).
- **Body finding outside the PR diff** → it has no thread and cannot get
  one; answer it in the body-findings comment (Steps 4b, 8).
- **Body format changed** → the parsed count differs from
  "Previously missed (N)" → stop and report (Step 4b).
- **Doc-only PR** → skip `check-quality`; pytest-codeblocks still applies
  (Step 6).
- **Threads outdated by this skill's own push** → reply/resolve still work
  by thread id (Step 8). **Foreign force-push mid-run** → `pull --ff-only`
  fails → stop and report (Step 3).
- **Polling timeout** → exit with state preserved and suggest a re-run
  (Steps 2, 9).
- **Branch already checked out in another worktree** → reuse it; skip
  removal (Steps 3, 10).
