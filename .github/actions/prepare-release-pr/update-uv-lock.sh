#!/bin/bash
set -eo pipefail

checkout_release_head() {
  local branch="$1" verified_head="$2"
  git fetch origin "$branch"
  # DWIM checkout: single remote → auto-creates local branch from
  # origin/$branch and sets upstream, so the bare `git push` below works.
  git checkout "$branch"
  if [[ -n "$verified_head" && "$(git rev-parse HEAD)" != "$verified_head" ]]; then
    echo "The release PR head changed before updating uv.lock." >&2
    return 1
  fi
}

commit_lockfile() {
  git config user.name "github-actions[bot]"
  git config user.email "github-actions[bot]@users.noreply.github.com"
  git add uv.lock
  git commit -m "chore: update uv.lock"
}

# Guard before jq so an empty/unset PR_DATA degrades to a skip
# regardless of jq version, instead of relying on jq's lenient
# handling of empty input.
if [ -z "${PR_DATA:-}" ]; then
  echo "No release PR data, skipping uv.lock update"
  exit 0
fi
PR_BRANCH=$(echo "$PR_DATA" | jq -r '.headBranchName // empty')
if [ -z "$PR_BRANCH" ]; then
  echo "No PR branch found, skipping uv.lock update"
  exit 0
fi

checkout_release_head "$PR_BRANCH" "$VERIFIED_HEAD"
uv lock

if git diff --quiet uv.lock; then
  echo "uv.lock is unchanged, skipping commit"
  exit 0
fi

commit_lockfile
# Credentials come from actions/checkout, configured with RELEASE_TOKEN (write).
git push
echo "sha=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
