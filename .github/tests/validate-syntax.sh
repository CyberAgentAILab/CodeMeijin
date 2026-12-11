#!/bin/bash
# Validates syntax of YAML, JSON, and TOML files

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m' # No Color

# Track failures
FAILED=0

# Validate YAML syntax
validate_yaml() {
    local file=$1
    local script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

    if [ ! -f "$file" ]; then
        echo -e "${YELLOW}○${NC} Skipping (file not found): $file"
        return 0
    fi

    echo -n "Validating YAML: $file ... "

    if python3 "$script_dir/validate_yaml.py" "$file" 2>/dev/null; then
        echo -e "${GREEN}✓${NC}"
        return 0
    else
        echo -e "${RED}✗${NC}"
        echo "  Error: Invalid YAML syntax"
        python3 "$script_dir/validate_yaml.py" "$file" 2>&1 | sed 's/^/  /'
        FAILED=1
        return 1
    fi
}

# Validate JSON syntax
validate_json() {
    local file=$1

    if [ ! -f "$file" ]; then
        echo -e "${YELLOW}○${NC} Skipping (file not found): $file"
        return 0
    fi

    echo -n "Validating JSON: $file ... "

    if jq empty "$file" 2>/dev/null; then
        echo -e "${GREEN}✓${NC}"
        return 0
    else
        echo -e "${RED}✗${NC}"
        echo "  Error: Invalid JSON syntax"
        jq empty "$file" 2>&1 | sed 's/^/  /'
        FAILED=1
        return 1
    fi
}

echo "Validating file syntax..."
echo ""

# Validate YAML workflow files
validate_yaml ".github/workflows/lint-commit.yml"
validate_yaml ".github/workflows/validate-pr-title.yml"
validate_yaml ".github/workflows/release-please.yml"
# Opt-in workflow: validate_yaml skips it when the scenario did not generate it.
validate_yaml ".github/workflows/check-python-quality.yml"

echo ""

# Validate JSON config files
validate_json "release-please-config.json"
validate_json ".release-please-manifest.json"

echo ""
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All syntax validations passed${NC}"
    exit 0
else
    echo -e "${RED}✗ Some syntax validations failed${NC}"
    exit 1
fi
