#!/bin/bash
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/setup-derivative/messages.sh"

render_workflow() {
    local filename="$1" line
    while IFS= read -r line; do
        case "$line" in
            *@@RELEASE_TYPE@@*) line=${line//@@RELEASE_TYPE@@/"$RELEASE_TYPE"} ;;
            *@@PACKAGE_NAME@@*) line=${line//@@PACKAGE_NAME@@/"$PACKAGE_NAME"} ;;
            *)
                line=${line//@@GUIDELINE_REPOSITORY@@/"$GUIDELINE_REPOSITORY"}
                line=${line//@@GUIDELINE_REF@@/"$GUIDELINE_REF"}
                ;;
        esac
        printf '%s\n' "$line"
    done < "$SCRIPT_DIR/setup-derivative/workflows/$filename" > ".github/workflows/$filename"
}

ignore_worktree_directory() {
    if ! grep -Fxq '/.worktrees/' .gitignore 2>/dev/null; then
        if [ -s .gitignore ] && [ -n "$(tail -c 1 .gitignore)" ]; then
            printf '\n' >> .gitignore
        fi
        printf '/.worktrees/\n' >> .gitignore
    fi
}

# Default values
# These can be overridden via command-line arguments
RELEASE_TYPE="simple"                      # Project type: simple, python, node, go, rust
PACKAGE_NAME=$(basename "$(pwd)")          # Default to current directory name
GUIDELINE_REPOSITORY="CyberAgentAILab/CodeMeijin"  # owner/name of the guideline repository
GUIDELINE_REF="v10.10.0"  # x-release-please-version
SKIP_RELEASES=false                        # Whether to skip release automation setup
WITH_PYTHON_QUALITY=false                  # Whether to add the Python quality check workflow
CONFIGURE_GITHUB=false

# Parse command-line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -t|--type)
            RELEASE_TYPE="$2"
            shift 2
            ;;
        -p|--package)
            PACKAGE_NAME="$2"
            shift 2
            ;;
        -s|--skip-releases)
            SKIP_RELEASES=true
            shift
            ;;
        -q|--with-python-quality)
            WITH_PYTHON_QUALITY=true
            shift
            ;;
        --configure-github)
            CONFIGURE_GITHUB=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            usage
            exit 0
            ;;
    esac
done

if [ "$CONFIGURE_GITHUB" = true ]; then
    set -o pipefail
    source "$SCRIPT_DIR/setup-derivative/configure-github.sh"
    configure_github "$WITH_PYTHON_QUALITY"
    exit 0
fi

# Generate validation workflows and the selected optional workflows.
echo -e "${BLUE}=== Setup Configuration ===${NC}"
echo "Release Type: $RELEASE_TYPE"
echo "Package Name: $PACKAGE_NAME"
echo "Skip Releases: $SKIP_RELEASES"
echo "Python Quality Check: $WITH_PYTHON_QUALITY"
echo ""

echo -e "${BLUE}Creating .github/workflows directory...${NC}"
mkdir -p .github/workflows

echo -e "${BLUE}Creating commit linting workflow...${NC}"
render_workflow lint-commit.yml
echo -e "${GREEN}✓ Created .github/workflows/lint-commit.yml${NC}"

echo -e "${BLUE}Creating branch name validation workflow...${NC}"
render_workflow validate-branch-name.yml
echo -e "${GREEN}✓ Created .github/workflows/validate-branch-name.yml${NC}"

render_workflow validate-pr-title.yml
echo -e "${GREEN}✓ Created .github/workflows/validate-pr-title.yml${NC}"

if [ "$SKIP_RELEASES" = false ]; then
    echo -e "${BLUE}Creating release automation workflow...${NC}"
    render_workflow release-please.yml
    echo -e "${GREEN}✓ Created .github/workflows/release-please.yml${NC}"
fi

if [ "$WITH_PYTHON_QUALITY" = true ]; then
    echo -e "${BLUE}Creating Python quality check workflow...${NC}"
    render_workflow check-python-quality.yml
    echo -e "${GREEN}✓ Created .github/workflows/check-python-quality.yml${NC}"
fi

source "$SCRIPT_DIR/setup-derivative/release-config.sh"

echo ""
echo -e "${BLUE}=== Creating Configuration Files ===${NC}"

RELEASE_CONFIG_TEMPLATE=$(find_release_config_template "$SCRIPT_DIR")
CURRENT_VERSION=$(get_version_from_tags "0.1.0")

# Generate release-please-config.json (ALWAYS created).
# Its changelog-sections list is the single source of truth for the allowed
# commit types, which the commit-lint workflow enforces on every repo —
# including --skip-releases repos. Only the release automation (the
# release-please workflow and manifest) is skipped below.
echo -e "${BLUE}Creating release-please-config.json...${NC}"
generate_release_config "$RELEASE_CONFIG_TEMPLATE" "$PACKAGE_NAME" "$RELEASE_TYPE"

if [ "$SKIP_RELEASES" = false ]; then
    echo -e "${BLUE}Creating .release-please-manifest.json...${NC}"
    generate_release_manifest "$CURRENT_VERSION"
fi

ignore_worktree_directory

print_setup_summary
