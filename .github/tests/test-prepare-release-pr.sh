#!/bin/bash
set -euo pipefail

test_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
action="$test_dir/../actions/prepare-release-pr"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

check_action_wiring() {
    python3 - "$action/action.yml" <<'PY'
from pathlib import Path
import sys

import yaml

action = yaml.safe_load(Path(sys.argv[1]).read_text())
steps = action["runs"]["steps"]
step_ids = [step.get("id") for step in steps]
assert step_ids.index("head") < step_ids.index("lock")
head = steps[step_ids.index("head")]
lock = steps[step_ids.index("lock")]
assert head["if"] == "inputs.verify-author == 'true'"
assert lock["if"] == "inputs.update-uv-lock == 'true'"
assert "verify-head.sh" in head["run"]
assert "update-uv-lock.sh" in lock["run"]
assert head["env"]["AUTHOR_ID"] == "${{ inputs.author-id }}"
assert head["env"]["PR_DATA"] == lock["env"]["PR_DATA"] == "${{ inputs.pull-request }}"
assert lock["env"]["VERIFIED_HEAD"] == "${{ steps.head.outputs.sha }}"
assert action["outputs"]["number"]["value"] == "${{ steps.head.outputs.number }}"
assert action["outputs"]["sha"]["value"] == "${{ steps.lock.outputs.sha || steps.head.outputs.sha }}"
PY
}

mkdir "$scratch/bin"
cat > "$scratch/bin/gh" <<'MOCK'
#!/bin/bash
set -euo pipefail
case "$*" in
    'api repos/example/project/pulls/40')
        jq -n --arg sha "$TEST_SHA" --arg branch "$TEST_BRANCH" --argjson author "${PR_AUTHOR_ID:-200}" '{
            state: "open", user: {id: $author},
            head: {ref: $branch, sha: $sha, repo: {id: 100}}, base: {ref: "main", repo: {id: 100}}
        }'
        ;;
    "api --method GET repos/example/project/actions/workflows/release-please.yml/runs -f event=push -f head_sha=$TEST_SHA -f branch=$TEST_BRANCH")
        jq -n --arg sha "$TEST_SHA" --arg branch "$TEST_BRANCH" --argjson actor "${PUSH_ACTOR_ID:-200}" '{
            workflow_runs: [{event: "push", actor: {id: $actor}, head_sha: $sha, head_branch: $branch}]
        }'
        ;;
    *) echo "Unexpected gh invocation: $*" >&2; exit 1 ;;
esac
MOCK
cat > "$scratch/bin/uv" <<'MOCK'
#!/bin/bash
set -euo pipefail
[[ "$*" == lock ]]
touch "$UV_CALLED"
if [[ "${UPDATE_LOCK:-false}" == true ]]; then
    printf 'updated lock\n' > uv.lock
fi
MOCK
printf '#!/bin/bash\nexit 0\n' > "$scratch/bin/sleep"
chmod +x "$scratch/bin/"*
export PATH="$scratch/bin:$PATH"
export GITHUB_REPOSITORY=example/project GITHUB_REF_NAME=main AUTHOR_ID=200
export TEST_BRANCH=release-please--branches--main
export UV_CALLED="$scratch/uv-called"

git init -q --bare --initial-branch=main "$scratch/origin.git"
git init -q --initial-branch=main "$scratch/seed"
cd "$scratch/seed"
git remote add origin "$scratch/origin.git"
git config user.name 'Release test'
git config user.email 'release-test@example.com'
printf 'initial lock\n' > uv.lock
git add uv.lock
git commit -qm 'chore: seed fixture'
git push -q origin main "HEAD:refs/heads/$TEST_BRANCH"
export TEST_SHA
TEST_SHA=$(git rev-parse HEAD)
export PR_DATA
PR_DATA=$(jq -n --arg branch "$TEST_BRANCH" '{number: 40, headBranchName: $branch}')

check_action_wiring

for identity in PR_AUTHOR_ID PUSH_ACTOR_ID; do
    output="$scratch/reject-$identity"
    : > "$output"
    if env "$identity=201" GITHUB_OUTPUT="$output" bash "$action/verify-head.sh"; then
        echo "Accepted the wrong identity from $identity." >&2
        exit 1
    fi
    test ! -s "$output"
done

head_output="$scratch/head-output"
GITHUB_OUTPUT="$head_output" bash "$action/verify-head.sh"
printf 'number=40\nsha=%s\n' "$TEST_SHA" | diff - "$head_output"
export VERIFIED_HEAD
VERIFIED_HEAD=$(sed -n 's/^sha=//p' "$head_output")

git clone -q "$scratch/origin.git" "$scratch/unchanged"
(
    cd "$scratch/unchanged"
    output="$scratch/unchanged-output"
    : > "$output"
    GITHUB_OUTPUT="$output" bash "$action/update-uv-lock.sh"
    test -f "$UV_CALLED"
    test ! -s "$output"
    test "$(git rev-parse HEAD)" = "$VERIFIED_HEAD"
)

git clone -q "$scratch/origin.git" "$scratch/changed"
(
    cd "$scratch/changed"
    output="$scratch/changed-output"
    UPDATE_LOCK=true GITHUB_OUTPUT="$output" bash "$action/update-uv-lock.sh"
    changed_sha=$(git rev-parse HEAD)
    test "$changed_sha" != "$VERIFIED_HEAD"
    test "$(git rev-parse HEAD^)" = "$VERIFIED_HEAD"
    test "$changed_sha" = "$(git --git-dir="$scratch/origin.git" rev-parse "refs/heads/$TEST_BRANCH")"
    printf 'sha=%s\n' "$changed_sha" | diff - "$output"
)

# The successful update moved the remote branch beyond the head we verified.
rm "$UV_CALLED"
git clone -q "$scratch/origin.git" "$scratch/moved"
(
    cd "$scratch/moved"
    output="$scratch/moved-output"
    : > "$output"
    if GITHUB_OUTPUT="$output" bash "$action/update-uv-lock.sh"; then
        echo "Accepted a branch that moved after verification." >&2
        exit 1
    fi
    test ! -e "$UV_CALLED"
    test ! -s "$output"
)
