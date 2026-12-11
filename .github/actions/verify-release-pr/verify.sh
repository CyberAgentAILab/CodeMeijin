#!/bin/bash
set -euo pipefail

read_release_candidate() {
    local event_path="$1"
    jq -er '
        . as $event | .pull_request as $pr |
        select(
            ($event.number | type) == "number"
            and ($pr.user.id | type) == "number"
            and $pr.base.repo.id == $event.repository.id
            and $pr.head.repo.id == $event.repository.id
            and $pr.base.ref == $event.repository.default_branch
            and ($pr.head.sha | strings | test("^[0-9a-f]{40}$"))
            and ($pr.base.sha | strings | test("^[0-9a-f]{40}$"))
        ) |
        ("release-please--branches--" + $pr.base.ref) as $prefix |
        select($pr.head.ref == $prefix or ($pr.head.ref | startswith($prefix + "--components--"))) |
        [$event.number, $pr.user.id, $pr.head.sha, $pr.head.ref,
          $pr.base.sha, $pr.base.ref, $event.repository.id] | @tsv
    ' "$event_path"
}

release_record_run_ids() {
    local record_name="$1" candidates
    candidates=$(gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts" -f name="$record_name") || return 1
    jq -r --arg name "$record_name" '
        .artifacts[] | select(.name == $name and .expired == false) |
        .workflow_run.id | numbers
    ' <<< "$candidates"
}

release_run_head() {
    local run_id="$1" base_branch="$2" repo_id="$3" workflow_id="$4"
    gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run_id" |
        jq -er --arg branch "$base_branch" --argjson repo "$repo_id" --argjson workflow "$workflow_id" '
            select(.event == "push" and .workflow_id == $workflow
              and .head_branch == $branch and .head_repository.id == $repo
              and .repository.id == $repo and .conclusion == "success") |
            .head_sha | strings | select(test("^[0-9a-f]{40}$"))
        '
}

is_ancestor_of_base() {
    local producer_sha="$1" base_sha="$2"
    [[ "$producer_sha" == "$base_sha" ]] ||
        gh api "repos/$GITHUB_REPOSITORY/compare/$producer_sha...$base_sha?per_page=1" |
            jq -e '.status == "ahead" or .status == "identical"' >/dev/null
}

has_release_record() {
    local record_name="$1" base_sha="$2" base_branch="$3" repo_id="$4" workflow_id="$5"
    local run_ids run_id producer_sha
    run_ids=$(release_record_run_ids "$record_name") || return 1
    [[ -n "$run_ids" ]] || return 1
    while IFS= read -r run_id; do
        if producer_sha=$(release_run_head "$run_id" "$base_branch" "$repo_id" "$workflow_id") &&
            is_ancestor_of_base "$producer_sha" "$base_sha"; then
            return 0
        fi
    done <<< "$run_ids"
    return 1
}

has_release_push() {
    local head_sha="$1" head_branch="$2" author_id="$3" repo_id="$4"
    # Release Please returns the PR number, so a later PR API response can
    # already show a newer commit. Verify the actor of the push for this SHA.
    gh api --method GET "repos/$GITHUB_REPOSITORY/actions/workflows/release-please.yml/runs" \
        -f event=push -f head_sha="$head_sha" -f branch="$head_branch" |
        jq -e --arg sha "$head_sha" --arg branch "$head_branch" \
            --argjson author "$author_id" --argjson repo "$repo_id" '
                any(.workflow_runs[];
                    .event == "push" and .head_sha == $sha and .head_branch == $branch
                    and .actor.id == $author and .head_repository.id == $repo)
            ' >/dev/null
}

if [[ "$GITHUB_EVENT_NAME" == pull_request ]] && candidate=$(read_release_candidate "$GITHUB_EVENT_PATH") &&
    workflow_id=$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/release-please.yml" |
        jq -er '.id | numbers'); then
    IFS=$'\t' read -r pr_number author_id head_sha head_branch base_sha base_branch repo_id <<< "$candidate"
    record_name="release-pr-$pr_number-$author_id-$head_sha"

    # The pull_request event can arrive before the release job uploads the record.
    for attempt in {1..13}; do
        if has_release_record "$record_name" "$base_sha" "$base_branch" "$repo_id" "$workflow_id" &&
            has_release_push "$head_sha" "$head_branch" "$author_id" "$repo_id"; then
            echo 'verified=true' >> "$GITHUB_OUTPUT"
            exit 0
        fi
        if [[ "$attempt" != 13 ]]; then sleep 10; fi
    done
    echo "No matching release workflow record for PR #$pr_number at $head_sha."
fi
echo 'verified=false' >> "$GITHUB_OUTPUT"
