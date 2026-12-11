#!/bin/bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
setup="$script_dir/../../scripts/setup-derivative-repo.sh"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cd "$scratch"

mkdir bin
git init -q
git remote add origin git@github.com:example/derivative.git
export PATH="$scratch/bin:$PATH"

# Model the GitHub endpoints with local fixtures. Mutations are recorded so
# the test can compare the create and update payloads and validate their fields.
cat > bin/gh <<'EOF'
#!/bin/bash
set -euo pipefail
[[ "$1 $2 $3" == 'api --hostname github.com' ]]
shift 3
case "$*" in
    'repos/example/derivative/contents/.github/workflows')
        cat workflows.json
        ;;
    'repos/example/derivative/contents/release-please-config.json --silent')
        ;;
    'repos/example/derivative/rulesets?includes_parents=false&per_page=100 --paginate --slurp')
        cat rulesets.json
        ;;
    '--method PATCH repos/example/derivative --silent -F allow_squash_merge=true -F allow_merge_commit=true -F allow_rebase_merge=false -F delete_branch_on_merge=true -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY')
        touch settings-patched
        ;;
    '--method POST repos/example/derivative/rulesets --input - --silent')
        test ! -e created.json
        cat > created.json
        ;;
    '--method PUT repos/example/derivative/rulesets/42 --input - --silent')
        cat > updated.json
        ;;
    *)
        echo "Unexpected gh invocation: $*" >&2
        touch unexpected-call
        exit 1
        ;;
esac
EOF
chmod +x bin/gh

# File generation works without calling the GitHub API.
printf 'local.txt' > .gitignore
"$setup" --with-python-quality >/dev/null
printf 'local.txt\n/.worktrees/\n' | diff - .gitignore
test ! -e unexpected-call

echo '[]' > workflows.json
if "$setup" --configure-github; then
    echo "Configuration should fail while the workflows are absent from the default branch." >&2
    exit 1
fi
test ! -e settings-patched

jq -n '["lint-commit.yml", "validate-branch-name.yml", "validate-pr-title.yml"] |
    map({name: ., type: "file"})' > workflows.json
if "$setup" --configure-github --with-python-quality; then
    echo "Configuration should fail if the requested quality check is missing." >&2
    exit 1
fi
test ! -e settings-patched

echo '[[{"id":1,"name":"custom"}],[]]' > rulesets.json
cp .github/workflows/release-please.yml local-workflow.yml
"$setup" --configure-github
test -e settings-patched
diff local-workflow.yml .github/workflows/release-please.yml
jq -e '
    .name == "codemeijin" and .target == "branch" and .enforcement == "active"
    and .conditions.ref_name == {include: ["~DEFAULT_BRANCH"], exclude: []}
    and ([.rules[].type] == ["deletion", "non_fast_forward", "pull_request", "required_status_checks"])
    and (.rules[2].parameters | .required_approving_review_count == 0
        and .allowed_merge_methods == ["squash","merge"])
    and (.rules[3].parameters.required_status_checks |
        all(.[]; .integration_id == 15368)
        and map(.context) == ["lint-commits / check-commit", "validate / validate-branch-name",
            "validate-pr-title / validate-pr-title"])
' created.json >/dev/null

echo '[[{"id":1,"name":"custom"}],[{"id":42,"name":"codemeijin"}]]' > rulesets.json
"$setup" --configure-github
diff created.json updated.json

jq '. + [{name: "check-python-quality.yml", type: "file"}]' workflows.json > quality-workflows.json
mv quality-workflows.json workflows.json
"$setup" --configure-github
jq -e '
    .rules[3].parameters.required_status_checks |
    length == 4 and last == {context: "check-python-quality / check-python-quality", integration_id: 15368}
' updated.json >/dev/null
test ! -e unexpected-call
