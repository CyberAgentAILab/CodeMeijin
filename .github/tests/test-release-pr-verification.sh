#!/bin/bash
set -euo pipefail

test_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
verify="$test_dir/../actions/verify-release-pr/verify.sh"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export GITHUB_EVENT_NAME=pull_request
export GITHUB_EVENT_PATH="$scratch/event.json"
export GITHUB_REPOSITORY=example/project
export GITHUB_OUTPUT="$scratch/output"
export PATH="$scratch:$PATH"
export TEST_SHA=0123456789abcdef0123456789abcdef01234567
export TEST_BASE_SHA=456789abcdef0123456789abcdef0123456789ab

jq -n --arg sha "$TEST_SHA" --arg base "$TEST_BASE_SHA" '{
    number: 40, repository: {id: 100, default_branch: "main"},
    pull_request: {
        user: {id: 200}, base: {ref: "main", repo: {id: 100}, sha: $base},
        head: {ref: "release-please--branches--main", repo: {id: 100}, sha: $sha}
    }
}' > "$GITHUB_EVENT_PATH"

cat > "$scratch/gh" <<'MOCK'
#!/bin/bash
set -euo pipefail
echo "$*" >> "${GITHUB_OUTPUT}.calls"
case "$*" in
    'api repos/example/project/actions/workflows/release-please.yml')
        echo '{"id":37}'
        ;;
    'api --method GET repos/example/project/actions/artifacts -f name=release-pr-40-200-'*)
        if [[ "${DELAY_RECORD:-false}" == true && ! -e "${GITHUB_OUTPUT}.delayed" ]]; then
            touch "${GITHUB_OUTPUT}.delayed"
            echo '{"artifacts":[]}'
            exit 0
        fi
        jq -n --arg name "release-pr-40-200-$TEST_SHA" --argjson expired "${EXPIRED:-false}" \
            '{artifacts:[{name:$name, expired:$expired, workflow_run:{id:48}}]}'
        ;;
    'api repos/example/project/actions/runs/48')
        jq -n --argjson workflow "${PRODUCER_WORKFLOW:-37}" \
            --arg ref "${PRODUCER_SHA:-$TEST_BASE_SHA}" \
            '{event:"push",workflow_id:$workflow,head_branch:"main",status:"completed",conclusion:"success",
              head_sha:$ref,repository:{id:100},head_repository:{id:100}}'
        ;;
    'api repos/example/project/compare/'*)
        jq -n --arg status "${ANCESTRY:-ahead}" '{status:$status}'
        ;;
    'api --method GET repos/example/project/actions/workflows/release-please.yml/runs '*)
        jq -n --arg sha "$TEST_SHA" --argjson actor "${PUSH_ACTOR:-200}" \
            '{workflow_runs:[{event:"push",actor:{id:$actor},head_sha:$sha,
                 head_branch:"release-please--branches--main",head_repository:{id:100}}]}'
        ;;
    *) echo "Unexpected GitHub API call: $*" >&2; exit 1 ;;
esac
MOCK
printf '#!/bin/bash\nexit 0\n' > "$scratch/sleep"
chmod +x "$scratch/gh" "$scratch/sleep"

bash "$verify"
grep -Fxq 'verified=true' "$GITHUB_OUTPUT"
for fixture in "PRODUCER_SHA=$TEST_SHA" 'DELAY_RECORD=true'; do
    : > "$GITHUB_OUTPUT"
    env "$fixture" bash "$verify"
    grep -Fxq 'verified=true' "$GITHUB_OUTPUT"
done
for fixture in 'EXPIRED=true' 'PRODUCER_WORKFLOW=99' 'PUSH_ACTOR=900'; do
    : > "$GITHUB_OUTPUT"
    env "$fixture" bash "$verify"
    grep -Fxq 'verified=false' "$GITHUB_OUTPUT"
done
: > "$GITHUB_OUTPUT"
jq --arg sha "$TEST_BASE_SHA" '.pull_request.head.sha = $sha' "$GITHUB_EVENT_PATH" > "$scratch/updated.json"
GITHUB_EVENT_PATH="$scratch/updated.json" bash "$verify"
grep -Fxq 'verified=false' "$GITHUB_OUTPUT"

: > "$GITHUB_OUTPUT"
PRODUCER_SHA="$TEST_SHA" ANCESTRY=diverged bash "$verify"
grep -Fxq 'verified=false' "$GITHUB_OUTPUT"

: > "$GITHUB_OUTPUT"
: > "${GITHUB_OUTPUT}.calls"
jq '.pull_request.head.repo.id = 999' "$GITHUB_EVENT_PATH" > "$scratch/fork.json"
GITHUB_EVENT_PATH="$scratch/fork.json" bash "$verify"
grep -Fxq 'verified=false' "$GITHUB_OUTPUT"
test ! -s "${GITHUB_OUTPUT}.calls"
