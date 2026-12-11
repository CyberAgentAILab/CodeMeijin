#!/bin/bash
# Tests that commit-message validation works against the allowed commit
# types declared in release-please-config.json (the single source of truth).

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Track failures
FAILED=0

# Locate the validator relative to this test script so it runs from any cwd.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VALIDATOR="$SCRIPT_DIR/../../scripts/validate_commit_messages.py"

echo "Testing commit-message validation..."
echo ""

if [ ! -f "$VALIDATOR" ]; then
    echo -e "${RED}✗${NC} validator not found at $VALIDATOR"
    exit 1
fi

# Build a self-contained config so the test does not depend on whether the
# derivative repo generated release-please-config.json (e.g. skip-releases).
TMP_CONFIG="$(mktemp)"
trap 'rm -f "$TMP_CONFIG"' EXIT
cat > "$TMP_CONFIG" <<'EOF'
{
  "packages": {
    ".": {
      "changelog-sections": [
        {"type": "feat"},
        {"type": "fix"},
        {"type": "docs"},
        {"type": "test"},
        {"type": "refactor"},
        {"type": "chore"}
      ]
    }
  }
}
EOF

# Validate a single commit message.
#
# Arguments:
#   $1 - message: the commit subject to check
#   $2 - should_pass: "true" if the message must be accepted
#   $3 - description: human-readable test label
#   $4 - extra_flag: optional validator flag (e.g. --allow-revert-commits)
test_commit_message() {
    local message=$1
    local should_pass=$2
    local description=$3
    local extra_flag=${4:-}

    echo -n "Testing: $description ... "

    # Capture the validator output so an unexpected failure can be diagnosed
    # in CI, rather than being swallowed by a redirect to /dev/null. The
    # substitution runs inside `if` so a non-zero exit does not trip `set -e`.
    local output status
    if output=$(python3 "$VALIDATOR" --config "$TMP_CONFIG" $extra_flag \
        --message "$message" 2>&1); then
        status=0
    else
        status=$?
    fi

    if [ "$status" -eq 0 ]; then
        if [ "$should_pass" = "true" ]; then
            echo -e "${GREEN}✓${NC} (correctly passed)"
        else
            echo -e "${RED}✗${NC} (should have failed)"
            echo "  Message: $message"
            FAILED=1
        fi
    elif [ "$should_pass" = "false" ] && [ "$status" -eq 1 ]; then
        echo -e "${GREEN}✓${NC} (correctly failed)"
    elif [ "$should_pass" = "false" ]; then
        # Exit 1 means "invalid commit message"; anything else (e.g. 2) is
        # the validator itself erroring out, which must not count as a pass.
        echo -e "${RED}✗${NC} (validator error, exit $status; expected invalid-message exit 1)"
        echo "  Message: $message"
        echo "$output" | sed 's/^/  /'
        FAILED=1
    else
        echo -e "${RED}✗${NC} (should have passed)"
        echo "  Message: $message"
        echo "$output" | sed 's/^/  /'
        FAILED=1
    fi
}

echo "Testing valid commit messages (listed types)..."
echo ""
test_commit_message "feat: add user authentication" true "feat with description"
test_commit_message "fix: correct null pointer error" true "fix with description"
test_commit_message "docs: update installation guide" true "docs with description"
test_commit_message "test: add unit tests for parser" true "test with description"
test_commit_message "refactor: simplify validation" true "refactor with description"
test_commit_message "chore: update dependencies" true "chore with description"
test_commit_message "feat(api): add new endpoint" true "feat with scope"
test_commit_message "fix(ui)!: breaking button change" true "breaking change"

echo ""
echo "Testing invalid commit messages..."
echo ""
test_commit_message "added feature" false "no type prefix"
test_commit_message "feat:no space after colon" false "missing space"
test_commit_message "feat:" false "no description"
test_commit_message "feat:   " false "whitespace-only description"
test_commit_message "FEAT: uppercase type" false "uppercase type"
test_commit_message "feature: add something" false "invalid type"
test_commit_message "feat add something" false "missing colon"
# 'perf' is a valid Conventional Commits type but is NOT in this config's
# changelog-sections, so it must be rejected (source-of-truth enforcement).
test_commit_message "perf: speed up parser" false "type absent from config"

echo ""
echo "Testing workflow noise (always accepted: erased by squash/autosquash)..."
echo ""
test_commit_message "Merge branch 'main' into feature" true "merge accepted by default"
test_commit_message "fixup! feat: add thing" true "fixup! accepted by default"
test_commit_message "squash! feat: add thing" true "squash! accepted by default"
test_commit_message "amend! feat: add thing" true "amend! accepted by default"

echo ""
echo "Testing Revert/Reapply (rejected by default, allowed via opt-out)..."
echo ""
test_commit_message "Revert \"feat: add thing\"" false "revert rejected (strict)"
test_commit_message "Reapply \"feat: add thing\"" false "reapply rejected (strict)"
test_commit_message "Revert \"feat: add thing\"" true \
    "revert allowed with opt-out" "--allow-revert-commits"
test_commit_message "Reapply \"feat: add thing\"" true \
    "reapply allowed with opt-out" "--allow-revert-commits"

echo ""
echo "Testing GitHub web-UI default subjects (always rejected)..."
echo ""
test_commit_message "Update README.md" false "web-UI update subject rejected"
test_commit_message "Add files via upload" false "web-UI upload subject rejected"

echo ""
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All commit linting tests passed${NC}"
    exit 0
else
    echo -e "${RED}✗ Some commit linting tests failed${NC}"
    exit 1
fi
