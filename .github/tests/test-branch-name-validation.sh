#!/bin/bash
# Comprehensive test suite for branch name validation
# Tests 30+ scenarios to ensure validation logic works correctly

set -e

SCRIPT_PATH="$(dirname "${BASH_SOURCE[0]}")/../../scripts/validate-branch-name.sh"
FAILED=0

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

test_branch_name() {
    local branch_name=$1
    local should_pass=$2
    local description=$3

    if "$SCRIPT_PATH" "$branch_name" --quiet &> /dev/null; then
        if [ "$should_pass" = "true" ]; then
            echo -e "${GREEN}✓${NC} $description: $branch_name (correctly passed)"
        else
            echo -e "${RED}✗${NC} $description: $branch_name (should have failed)"
            FAILED=1
        fi
    else
        if [ "$should_pass" = "false" ]; then
            echo -e "${GREEN}✓${NC} $description: $branch_name (correctly failed)"
        else
            echo -e "${RED}✗${NC} $description: $branch_name (should have passed)"
            FAILED=1
        fi
    fi
}

echo "Testing branch name validation..."
echo ""

# Valid branch names - All types
echo "=== Valid branch names - All types ==="
test_branch_name "feat/42-user-auth" true "feat type"
test_branch_name "fix/123-bug-fix" true "fix type"
test_branch_name "docs/45-api-docs" true "docs type"
test_branch_name "refactor/99-cleanup" true "refactor type"
test_branch_name "test/7-add-tests" true "test type"
test_branch_name "chore/88-maintenance" true "chore type"
test_branch_name "ci/58-update-github-actions" true "ci type"
test_branch_name "build/15-migrate-to-vite" true "build type"
test_branch_name "perf/23-optimize-database-queries" true "perf type"
test_branch_name "milestone/3-flatten-module-hierarchy" true "milestone type"

# Valid branch names - Different issue numbers
echo ""
echo "=== Valid branch names - Different issue numbers ==="
test_branch_name "feat/1-simple" true "single digit issue"
test_branch_name "feat/999-complex" true "multi-digit issue"
test_branch_name "feat/12345-large-issue" true "large issue number"

# Valid branch names - Different descriptions
echo ""
echo "=== Valid branch names - Different descriptions ==="
test_branch_name "feat/42-a" true "single letter description"
test_branch_name "feat/42-test-123" true "description with numbers"
test_branch_name "feat/42-very-long-feature-name-with-many-words" true "long description"
test_branch_name "feat/42-api-v2-implementation" true "description with numbers in middle"

# Invalid branch names - Wrong type abbreviations
echo ""
echo "=== Invalid branch names - Wrong type abbreviations ==="
test_branch_name "feature/42-test" false "full word feature (should be feat)"
test_branch_name "milestone/flatten-module-hierarchy" false "milestone missing issue number"
test_branch_name "bugfix/42-test" false "bugfix instead of fix"
test_branch_name "doc/42-test" false "doc instead of docs"
test_branch_name "ref/42-test" false "ref instead of refactor"
test_branch_name "tests/42-test" false "tests instead of test"

# Invalid branch names - Missing parts
echo ""
echo "=== Invalid branch names - Missing parts ==="
test_branch_name "feat/user-auth" false "missing issue number"
test_branch_name "feat/42" false "missing description"
test_branch_name "42-user-auth" false "missing type"
test_branch_name "feat/" false "missing issue and description"
test_branch_name "feat/42-" false "empty description"

# Invalid branch names - Wrong format
echo ""
echo "=== Invalid branch names - Wrong format ==="
test_branch_name "feat/42-User-Auth" false "uppercase in description"
test_branch_name "feat/42-USER-AUTH" false "all uppercase description"
test_branch_name "feat/42-user_auth" false "underscore instead of hyphen"
test_branch_name "feat/42-user auth" false "space in description"
test_branch_name "feat/42-user.auth" false "dot in description"

# Invalid branch names - Wrong issue format
echo ""
echo "=== Invalid branch names - Wrong issue format ==="
test_branch_name "feat/issue-42-auth" false "issue prefix before number"
test_branch_name "feat/#42-auth" false "hash before issue number"
test_branch_name "feat/abc-auth" false "non-numeric issue"
test_branch_name "feat/v42-auth" false "version prefix before number"

# Invalid branch names - No delimiter
echo ""
echo "=== Invalid branch names - No delimiter ==="
test_branch_name "feat-42-auth" false "hyphen instead of slash after type"
test_branch_name "feat42-auth" false "no delimiter after type"
test_branch_name "feat/42auth" false "no hyphen between issue and description"

# Edge cases
echo ""
echo "=== Edge cases ==="
test_branch_name "" false "empty string"
test_branch_name "feat" false "only type"
test_branch_name "/42-test" false "missing type with slash"
test_branch_name "feat/0-test" true "zero issue number (technically valid)"

# Summary
echo ""
echo "========================================"
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"
    exit 1
fi
