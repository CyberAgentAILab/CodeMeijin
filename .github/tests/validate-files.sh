#!/bin/bash
# Validates that expected files exist based on scenario

set -e

# Default values
CHECK_RELEASE=true
CHECK_QUALITY=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --check-release=*)
            CHECK_RELEASE="${1#*=}"
            shift
            ;;
        --check-quality=*)
            CHECK_QUALITY="${1#*=}"
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Track failures
FAILED=0

# Check if file exists
check_file() {
    local file=$1
    local required=$2

    if [ -f "$file" ]; then
        echo -e "${GREEN}✓${NC} Found: $file"
        return 0
    else
        if [ "$required" = "true" ]; then
            echo -e "${RED}✗${NC} Missing required file: $file"
            FAILED=1
        else
            echo -e "${GREEN}○${NC} Optional file not present (expected): $file"
        fi
        return 1
    fi
}

# Check if file does NOT exist (for negative tests)
check_file_absent() {
    local file=$1

    if [ ! -f "$file" ]; then
        echo -e "${GREEN}✓${NC} Correctly absent: $file"
        return 0
    else
        echo -e "${RED}✗${NC} File should not exist: $file"
        FAILED=1
        return 1
    fi
}

echo "Validating file existence..."
echo "CHECK_RELEASE=$CHECK_RELEASE"
echo ""

# Always required files
# release-please-config.json is always generated: its changelog-sections is
# the single source of truth for allowed commit types, enforced on every repo.
check_file ".github/workflows/lint-commit.yml" true
check_file ".github/workflows/validate-branch-name.yml" true
check_file ".github/workflows/validate-pr-title.yml" true
test "$(grep -Fxc '/.worktrees/' .gitignore)" -eq 1
# .cz.toml is no longer generated (#428).
check_file_absent ".cz.toml"
check_file "release-please-config.json" true

# Release automation files (conditional)
if [ "$CHECK_RELEASE" = "true" ]; then
    echo ""
    echo "Checking release automation files..."
    check_file ".github/workflows/release-please.yml" true
    check_file ".release-please-manifest.json" true
else
    echo ""
    echo "Verifying release automation files are absent (--skip-releases mode)..."
    check_file_absent ".github/workflows/release-please.yml"
    check_file_absent ".release-please-manifest.json"
fi

# Python quality check workflow (opt-in, conditional)
if [ "$CHECK_QUALITY" = "true" ]; then
    echo ""
    echo "Checking Python quality workflow..."
    check_file ".github/workflows/check-python-quality.yml" true
else
    echo ""
    echo "Verifying Python quality workflow is absent (not opted in)..."
    check_file_absent ".github/workflows/check-python-quality.yml"
fi

echo ""
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All file existence checks passed${NC}"
    exit 0
else
    echo -e "${RED}✗ Some file checks failed${NC}"
    exit 1
fi
