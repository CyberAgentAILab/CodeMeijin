#!/bin/bash
# End-to-end test for branch name validation workflow in derivative repositories
# Validates workflow configuration and simulates developer scenarios

set -e

WORKFLOW_FILE=".github/workflows/validate-branch-name.yml"
VALIDATION_SCRIPT="../guideline/scripts/validate-branch-name.sh"
FAILED=0

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

test_passed() {
    echo -e "${GREEN}✓${NC} $1"
}

test_failed() {
    echo -e "${RED}✗${NC} $1"
    FAILED=1
}

echo "Testing derivative repository branch workflow..."
echo ""

# Test 1: Workflow file exists
echo "=== Test 1: Workflow file existence ==="
if [ -f "$WORKFLOW_FILE" ]; then
    test_passed "Workflow file exists: $WORKFLOW_FILE"
else
    test_failed "Workflow file not found: $WORKFLOW_FILE"
    exit 1
fi

# Test 2: Workflow references the branch validator action
echo ""
echo "=== Test 2: Workflow references ==="
if grep -Fq "uses: CyberAgentAILab/CodeMeijin/.github/actions/validate-branch-name@" "$WORKFLOW_FILE"; then
    test_passed "Workflow references the branch validator action"
else
    test_failed "Workflow does not reference the branch validator action"
fi

# Test 3: Workflow triggers on pull requests
echo ""
echo "=== Test 3: Workflow triggers ==="
if grep -q "pull_request" "$WORKFLOW_FILE"; then
    test_passed "Workflow triggers on pull_request"
else
    test_failed "Workflow should trigger on pull_request"
fi

# Test 4: Workflow has proper job configuration
echo ""
echo "=== Test 4: Workflow configuration ==="
if grep -q "jobs:" "$WORKFLOW_FILE" && grep -Fq 'name: validate / validate-branch-name' "$WORKFLOW_FILE"; then
    test_passed "Workflow reports the required branch check name"
else
    test_failed "Workflow missing proper job configuration"
fi

# Test 5: Developer scenario - valid branch names
echo ""
echo "=== Test 5: Developer scenarios - Valid branches ==="

if "$VALIDATION_SCRIPT" "feat/42-user-authentication" --quiet; then
    test_passed "Scenario: Developer creates feat branch (valid)"
else
    test_failed "Scenario: Valid feat branch should pass"
fi

if "$VALIDATION_SCRIPT" "fix/123-database-bug" --quiet; then
    test_passed "Scenario: Developer creates fix branch (valid)"
else
    test_failed "Scenario: Valid fix branch should pass"
fi

if "$VALIDATION_SCRIPT" "docs/45-update-readme" --quiet; then
    test_passed "Scenario: Developer creates docs branch (valid)"
else
    test_failed "Scenario: Valid docs branch should pass"
fi

# Test 6: Developer scenario - invalid branch names
echo ""
echo "=== Test 6: Developer scenarios - Invalid branches ==="

if ! "$VALIDATION_SCRIPT" "feat/user-authentication" --quiet 2>/dev/null; then
    test_passed "Scenario: Developer forgets issue number (correctly rejected)"
else
    test_failed "Scenario: Branch without issue number should be rejected"
fi

if ! "$VALIDATION_SCRIPT" "feature/42-authentication" --quiet 2>/dev/null; then
    test_passed "Scenario: Developer uses full word 'feature' instead of 'feat' (correctly rejected)"
else
    test_failed "Scenario: 'feature/' type should be rejected"
fi

if ! "$VALIDATION_SCRIPT" "feat/42-User-Auth" --quiet 2>/dev/null; then
    test_passed "Scenario: Developer uses uppercase (correctly rejected)"
else
    test_failed "Scenario: Uppercase in description should be rejected"
fi

if ! "$VALIDATION_SCRIPT" "my-feature-branch" --quiet 2>/dev/null; then
    test_passed "Scenario: Developer uses free-form name (correctly rejected)"
else
    test_failed "Scenario: Free-form branch name should be rejected"
fi

# Test 7: Validation script provides helpful error messages
echo ""
echo "=== Test 7: Error message quality ==="
ERROR_OUTPUT=$("$VALIDATION_SCRIPT" "invalid-branch" 2>&1 || true)

if echo "$ERROR_OUTPUT" | grep -q "Branch names must follow the format:"; then
    test_passed "Error message explains the format"
else
    test_failed "Error message should explain the format"
fi

if echo "$ERROR_OUTPUT" | grep -q "Valid types:"; then
    test_passed "Error message lists valid types"
else
    test_failed "Error message should list valid types"
fi

if echo "$ERROR_OUTPUT" | grep -q "Examples:"; then
    test_passed "Error message provides examples"
else
    test_failed "Error message should provide examples"
fi

# Summary
echo ""
echo "========================================"
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All derivative workflow tests passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some derivative workflow tests failed${NC}"
    exit 1
fi
