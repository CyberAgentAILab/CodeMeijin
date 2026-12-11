github_repository() {
    local origin
    origin=$(git remote get-url origin) || return 1
    local github_url='^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)([A-Za-z0-9-]+/[A-Za-z0-9_.-]+)/?$'
    if [[ ! "$origin" =~ $github_url ]]; then
        echo "Expected origin to be a github.com repository (HTTPS or SSH)." >&2
        return 1
    fi
    printf '%s\n' "${BASH_REMATCH[2]%.git}"
}

github_api() {
    gh api --hostname github.com "$@"
}

required_check_contexts() {
    local workflows="$1" require_python_quality="$2"
    local contexts=(
        'lint-commits / check-commit'
        'validate / validate-branch-name'
        'validate-pr-title / validate-pr-title'
    )
    if jq -e 'any(.[]; .name == "check-python-quality.yml" and .type == "file")' \
        <<< "$workflows" >/dev/null; then
        contexts+=('check-python-quality / check-python-quality')
    elif [ "$require_python_quality" = true ]; then
        echo "Merge check-python-quality.yml into the default branch before enabling its check." >&2
        return 1
    fi
    printf '%s\n' "${contexts[@]}"
}

read_published_setup_workflows() {
    local endpoint="$1" workflows
    if ! workflows=$(github_api "$endpoint/contents/.github/workflows") ||
        ! jq -e '
            [ .[] | select(.type == "file") | .name ] as $files
            | ["lint-commit.yml", "validate-branch-name.yml", "validate-pr-title.yml"] - $files == []
        ' <<< "$workflows" >/dev/null ||
        ! github_api "$endpoint/contents/release-please-config.json" --silent; then
        echo "Merge the generated validation workflows and release-please-config.json into the default branch before configuring GitHub." >&2
        return 1
    fi

    printf '%s\n' "$workflows"
}

find_ruleset_id() {
    local endpoint="$1" ruleset_name="$2"
    github_api "$endpoint/rulesets?includes_parents=false&per_page=100" --paginate --slurp |
        jq -r --arg name "$ruleset_name" '
            [ .[][] | select(.name == $name) ] |
            if length > 1 then error("Multiple repository rulesets are named " + $name)
            else .[0].id // empty end
        '
}

configure_merge_settings() {
    local endpoint="$1"
    github_api --method PATCH "$endpoint" --silent \
        -F allow_squash_merge=true -F allow_merge_commit=true -F allow_rebase_merge=false \
        -F delete_branch_on_merge=true -f squash_merge_commit_title=PR_TITLE \
        -f squash_merge_commit_message=PR_BODY
}

build_ruleset_payload() {
    local ruleset_name="$1" contexts="$2"
    # 15368 is the GitHub Actions app on github.com. Restrict required checks
    # to results from that app.
    jq -n --arg name "$ruleset_name" --arg contexts "$contexts" '{
        name: $name,
        target: "branch",
        enforcement: "active",
        conditions: {ref_name: {include: ["~DEFAULT_BRANCH"], exclude: []}},
        rules: [
            {type: "deletion"},
            {type: "non_fast_forward"},
            {type: "pull_request", parameters: {
                allowed_merge_methods: ["squash", "merge"],
                dismiss_stale_reviews_on_push: false,
                require_code_owner_review: false,
                require_last_push_approval: false,
                required_approving_review_count: 0,
                required_review_thread_resolution: false
            }},
            {type: "required_status_checks", parameters: {
                strict_required_status_checks_policy: false,
                required_status_checks: ($contexts | split("\n") |
                    map({context: ., integration_id: 15368}))
            }}
        ]
    }'
}

save_ruleset() {
    local endpoint="$1" ruleset_id="$2"
    local method=POST ruleset_endpoint="$endpoint/rulesets"
    if [ -n "$ruleset_id" ]; then
        method=PUT
        ruleset_endpoint="$ruleset_endpoint/$ruleset_id"
    fi
    github_api --method "$method" "$ruleset_endpoint" --input - --silent
}

configure_github() {
    local require_python_quality="$1"
    if ! command -v gh >/dev/null || ! command -v jq >/dev/null; then
        echo "GitHub configuration requires gh and jq." >&2
        return 1
    fi

    local repository endpoint workflows contexts ruleset_id
    local ruleset_name='codemeijin'
    repository=$(github_repository)
    endpoint="repos/$repository"
    workflows=$(read_published_setup_workflows "$endpoint")
    contexts=$(required_check_contexts "$workflows" "$require_python_quality")
    ruleset_id=$(find_ruleset_id "$endpoint" "$ruleset_name")

    configure_merge_settings "$endpoint"
    build_ruleset_payload "$ruleset_name" "$contexts" | save_ruleset "$endpoint" "$ruleset_id"
    echo "Configured merge settings and the $ruleset_name ruleset for $repository."
}
