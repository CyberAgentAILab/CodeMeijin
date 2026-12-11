#!/bin/bash
# Tests that Release Please configuration is valid and complete

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m' # No Color

# Track failures
FAILED=0

echo "Testing Release Please configuration..."
echo ""

# Check required files exist
check_file() {
    local file=$1
    if [ ! -f "$file" ]; then
        echo -e "${RED}✗${NC} Required file not found: $file"
        FAILED=1
        return 1
    fi
    echo -e "${GREEN}✓${NC} Found: $file"
    return 0
}

check_file "release-please-config.json" || exit 1
check_file ".release-please-manifest.json" || exit 1

echo ""

# Validate release-please-config.json structure
echo "Validating release-please-config.json structure..."

# Validate release-please-config.json has required structure
echo "Checking release-please-config.json structure:"

# Track validation failures for this file
CONFIG_VALID=0

# Check if required fields exist
if ! jq -e '.packages' release-please-config.json > /dev/null 2>&1; then
    echo -e "  ${RED}✗${NC} Missing 'packages' field"
    FAILED=1
    CONFIG_VALID=1
fi

if ! jq -e '.packages["."]' release-please-config.json > /dev/null 2>&1; then
    echo -e "  ${RED}✗${NC} Missing root package '.'"
    FAILED=1
    CONFIG_VALID=1
fi

if ! jq -e '.packages["."]["package-name"]' release-please-config.json > /dev/null 2>&1; then
    echo -e "  ${RED}✗${NC} Missing 'package-name'"
    FAILED=1
    CONFIG_VALID=1
fi

if ! jq -e '.packages["."]["release-type"]' release-please-config.json > /dev/null 2>&1; then
    echo -e "  ${RED}✗${NC} Missing 'release-type'"
    FAILED=1
    CONFIG_VALID=1
fi

if ! jq -e '.packages["."]["changelog-sections"]' release-please-config.json > /dev/null 2>&1; then
    echo -e "  ${RED}✗${NC} Missing 'changelog-sections'"
    FAILED=1
    CONFIG_VALID=1
fi

if jq -e '.packages["."]["changelog-sections"]' release-please-config.json > /dev/null 2>&1; then
    if [ "$(jq -r '.packages["."]["changelog-sections"] | type' release-please-config.json)" != "array" ]; then
        echo -e "  ${RED}✗${NC} 'changelog-sections' must be an array"
        FAILED=1
        CONFIG_VALID=1
    fi

    if [ "$(jq -r '.packages["."]["changelog-sections"] | length' release-please-config.json)" -eq 0 ]; then
        echo -e "  ${RED}✗${NC} 'changelog-sections' must not be empty"
        FAILED=1
        CONFIG_VALID=1
    fi
fi

# Show success summary if all checks passed
if [ $CONFIG_VALID -eq 0 ]; then
    echo -e "  ${GREEN}✓${NC} All required fields present"
    package_name=$(jq -r '.packages["."]["package-name"]' release-please-config.json)
    release_type=$(jq -r '.packages["."]["release-type"]' release-please-config.json)
    sections_count=$(jq -r '.packages["."]["changelog-sections"] | length' release-please-config.json)
    echo "  Package: $package_name"
    echo "  Release type: $release_type"
    echo "  Changelog sections: $sections_count defined"
fi

echo ""

# Validate .release-please-manifest.json structure
echo "Validating .release-please-manifest.json structure..."

# Check that manifest has version for root package
version=$(jq -r '.["."] // "NOT_FOUND"' .release-please-manifest.json)

echo -n "Checking root package version ... "
if [ "$version" != "NOT_FOUND" ]; then
    echo -e "${GREEN}✓${NC} (version: $version)"

    # Validate version format (should be semver)
    if [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
        echo -e "${GREEN}✓${NC} Version format is valid semver"
    else
        echo -e "${YELLOW}⚠${NC} Version format may be non-standard: $version"
    fi
else
    echo -e "${RED}✗${NC}"
    echo "  Root package version not found in manifest"
    FAILED=1
fi

echo ""

# Validate changelog sections are properly defined
echo "Validating changelog sections..."

sections=$(jq -r '.packages["."]["changelog-sections"] | length' release-please-config.json)

echo -n "Checking changelog sections count ... "
if [ "$sections" -gt 0 ]; then
    echo -e "${GREEN}✓${NC} ($sections sections defined)"
else
    echo -e "${YELLOW}⚠${NC} No changelog sections defined"
fi

echo ""
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All Release Please configuration tests passed${NC}"
    exit 0
else
    echo -e "${RED}✗ Some Release Please configuration tests failed${NC}"
    exit 1
fi
