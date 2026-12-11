#!/bin/bash
# Validates that template substitutions and content are correct

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m' # No Color

# Default values
SCENARIO=""
ARGS=""
EXPECTED_PACKAGE=""
EXPECTED_TYPE="simple"
EXPECTED_VERSION="0.1.0"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --scenario=*)
            SCENARIO="${1#*=}"
            shift
            ;;
        --args=*)
            ARGS="${1#*=}"
            shift
            ;;
        --expected-version=*)
            EXPECTED_VERSION="${1#*=}"
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Parse expected values from args
if [[ "$ARGS" =~ --type[[:space:]]+([a-z]+) ]]; then
    EXPECTED_TYPE="${BASH_REMATCH[1]}"
fi

if [[ "$ARGS" =~ --package[[:space:]]+([a-zA-Z0-9_-]+) ]]; then
    EXPECTED_PACKAGE="${BASH_REMATCH[1]}"
fi

# Track failures
FAILED=0

# Check if content matches expected value
check_content() {
    local file=$1
    local pattern=$2
    local description=$3

    if [ ! -f "$file" ]; then
        echo -e "${YELLOW}○${NC} Skipping (file not found): $file"
        return 0
    fi

    echo -n "Checking $description in $file ... "

    if grep -q "$pattern" "$file"; then
        echo -e "${GREEN}✓${NC}"
        return 0
    else
        echo -e "${RED}✗${NC}"
        echo "  Expected pattern: $pattern"
        echo "  File content preview:"
        grep -A 2 -B 2 "${pattern%%:*}" "$file" 2>/dev/null | sed 's/^/  /' || echo "  (pattern not found)"
        FAILED=1
        return 1
    fi
}

# Check that content does NOT match pattern (for negative tests)
check_content_absent() {
    local file=$1
    local pattern=$2
    local description=$3

    if [ ! -f "$file" ]; then
        echo -e "${YELLOW}○${NC} Skipping (file not found): $file"
        return 0
    fi

    echo -n "Checking $description NOT in $file ... "

    if ! grep -q "$pattern" "$file"; then
        echo -e "${GREEN}✓${NC}"
        return 0
    else
        echo -e "${RED}✗${NC}"
        echo "  Pattern should not exist: $pattern"
        grep "$pattern" "$file" | sed 's/^/  /'
        FAILED=1
        return 1
    fi
}

echo "Validating file content..."
echo "Scenario: $SCENARIO"
echo "Args: $ARGS"
echo "Expected package: ${EXPECTED_PACKAGE:-<default>}"
echo "Expected type: $EXPECTED_TYPE"
echo "Expected version: $EXPECTED_VERSION"
echo ""

# Check workflow references to reusable workflows
check_content ".github/workflows/lint-commit.yml" \
    "uses: CyberAgentAILab/CodeMeijin/.github/actions/validate-commit-messages@" \
    "commit validator action reference"
check_content ".github/workflows/lint-commit.yml" \
    "name: lint-commits / check-commit" \
    "stable required commit check name"
check_content ".github/workflows/validate-branch-name.yml" \
    "name: validate / validate-branch-name" \
    "stable required branch check name"
check_content ".github/workflows/validate-branch-name.yml" \
    "uses: CyberAgentAILab/CodeMeijin/.github/actions/validate-branch-name@" \
    "branch validator action reference"
check_content ".github/workflows/validate-branch-name.yml" \
    "github.event.pull_request.user.login != 'dependabot\[bot\]'" \
    "Dependabot author exemption"
if [ -f .github/workflows/check-python-quality.yml ]; then
    check_content ".github/workflows/check-python-quality.yml" \
        "uses: CyberAgentAILab/CodeMeijin/.github/actions/check-python-quality@" \
        "Python quality action reference"
    check_content ".github/workflows/check-python-quality.yml" \
        "name: check-python-quality / check-python-quality" \
        "stable required Python check name"
    check_content_absent ".github/workflows/check-python-quality.yml" \
        'release-please--branches--\|/verify-release-pr@\|steps.release.outputs.verified' \
        "release PR exemption for Python quality"
fi

for workflow in lint-commit validate-branch-name; do
    check_content ".github/workflows/$workflow.yml" \
        'actions: read' \
        "permission to read release workflow records"
    check_content ".github/workflows/$workflow.yml" \
        '/verify-release-pr@' \
        "release record verification"
    check_content ".github/workflows/$workflow.yml" \
        "steps.release.outputs.verified != 'true'" \
        "run the validator on an unverified PR"
    check_content_absent ".github/workflows/$workflow.yml" \
        "startsWith(github.head_ref, 'release-please--branches--')" \
        "branch-name-only release exemption"
done

branch_workflow="coding_guideline/.github/workflows/validate-branch-name-reusable.yml"
check_content "$branch_workflow" \
    '!inputs.release-verified' \
    "caller-verified release exemption"
check_content_absent "$branch_workflow" \
    'release-please--branches--' \
    "branch-name-only release exemption for direct callers"
check_content_absent "coding_guideline/.github/workflows/check-python-quality-reusable.yml" \
    'release-please--branches--\|/verify-release-pr@\|release-verified' \
    "release PR exemption for reusable Python quality checks"

check_content ".github/workflows/validate-pr-title.yml" \
    "uses: CyberAgentAILab/CodeMeijin/.github/workflows/validate-pr-title-reusable.yml@" \
    "reusable PR title workflow reference"

for workflow in lint-commit validate-branch-name check-python-quality; do
    check_content_absent ".github/workflows/$workflow.yml" \
        "secrets: inherit" \
        "inherit all secrets"
done

if [ -f ".github/workflows/release-please.yml" ]; then
    check_content ".github/workflows/release-please.yml" \
        "uses: CyberAgentAILab/CodeMeijin/.github/workflows/release-please-reusable.yml" \
        "reusable release workflow reference"
    check_content ".github/workflows/release-please.yml" \
        'github-token: ${{ secrets.RELEASE_TOKEN }}' \
        "explicit release token mapping"
    check_content ".github/workflows/release-please.yml" \
        "contents: write" \
        "contents permission for the default token"
    check_content ".github/workflows/release-please.yml" \
        "pull-requests: write" \
        "pull request permission for the default token"
    check_content ".github/workflows/release-please.yml" \
        'record-release-author: ${{ needs.release-configuration.outputs.record-release-author' \
        "release author recording depends on the configured token"
    check_content ".github/workflows/release-please.yml" \
        'record-release-push:' \
        "run that records the release push actor and commit"
    check_content_absent ".github/workflows/release-please.yml" \
        "secrets: inherit" \
        "inherit all secrets"
fi

echo ""

# Check package name if specified
if [ -n "$EXPECTED_PACKAGE" ]; then
    # Package name is now only in the config file and workflow comments
    # Check it exists in release-please-config.json
    if [ -f "release-please-config.json" ]; then
        check_content "release-please-config.json" \
            "\"package-name\": \"$EXPECTED_PACKAGE\"" \
            "package name in config"
    fi

    # Also verify it's mentioned in the workflow comments for documentation
    if [ -f ".github/workflows/release-please.yml" ]; then
        check_content ".github/workflows/release-please.yml" \
            "Package Name: $EXPECTED_PACKAGE" \
            "package name documented in workflow comments"
    fi
fi

# Check release type
if [ -f "release-please-config.json" ]; then
    check_content "release-please-config.json" \
        "\"release-type\": \"$EXPECTED_TYPE\"" \
        "release type in config"
fi

echo ""

# Check version
if [ -f ".release-please-manifest.json" ]; then
    check_content ".release-please-manifest.json" \
        "\".\" *: *\"$EXPECTED_VERSION\"" \
        "version in manifest"
fi

echo ""

# Ensure no placeholder text leaked through
if [ -f "release-please-config.json" ]; then
    check_content_absent "release-please-config.json" \
        "codemeijin" \
        "no guideline repo name in release config"
fi

echo ""
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All content validations passed${NC}"
    exit 0
else
    echo -e "${RED}✗ Some content validations failed${NC}"
    exit 1
fi
