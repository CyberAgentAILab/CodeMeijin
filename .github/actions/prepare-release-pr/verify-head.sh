#!/bin/bash
set -euo pipefail

read_verified_pr_head() {
  local number="$1" branch="$2"
  gh api "repos/$GITHUB_REPOSITORY/pulls/$number" |
    jq -er --argjson author "$AUTHOR_ID" --arg branch "$branch" --arg base "$GITHUB_REF_NAME" '
      select(.state == "open" and .user.id == $author and .head.repo.id == .base.repo.id
        and .head.ref == $branch and .base.ref == $base) |
      .head.sha | select(test("^[0-9a-f]{40}$"))
    '
}

has_release_push() {
  local sha="$1" branch="$2"
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/workflows/release-please.yml/runs" \
      -f event=push -f head_sha="$sha" -f branch="$branch" |
      jq -e --argjson author "$AUTHOR_ID" --arg sha "$sha" --arg branch "$branch" '
        any(.workflow_runs[]; .event == "push" and .actor.id == $author
          and .head_sha == $sha and .head_branch == $branch)
      ' >/dev/null
}

number=$(jq -er '.number | select(type == "number" and . > 0)' <<< "$PR_DATA")
branch=$(jq -er '.headBranchName' <<< "$PR_DATA")
sha=$(read_verified_pr_head "$number" "$branch")

# GitHub can create the workflow run for the push after this API call.
for attempt in {1..7}; do
  if has_release_push "$sha" "$branch"; then
    printf 'number=%s\nsha=%s\n' "$number" "$sha" >> "$GITHUB_OUTPUT"
    exit 0
  fi
  if [[ "$attempt" != 7 ]]; then sleep 5; fi
done
echo "GitHub did not record a push of PR #$number at $sha by the release account." >&2
exit 1
