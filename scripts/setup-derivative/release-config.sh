# Replace the source only after sed succeeds. GNU and BSD sed use different -i flags.
sed_inplace() {
    local pattern="$1"
    local file="$2"
    sed "$pattern" "$file" > "$file.tmp" && mv "$file.tmp" "$file"
}

# Release Please stores versions without the leading v in Git version tags.
get_version_from_tags() {
    local default_version="${1:-0.1.0}"

    local latest_tag
    if latest_tag=$(git describe --tags --abbrev=0 2>/dev/null); then
        echo "${latest_tag#v}"
    else
        echo "$default_version"
    fi
}

find_release_config_template() {
    local script_dir="$1" guideline_root
    if [ -d "coding_guideline" ]; then
        guideline_root="$(cd "coding_guideline" && pwd)" || return 1
    else
        guideline_root="$(cd "$script_dir/.." && pwd)" || return 1
    fi

    if [ ! -f "$guideline_root/release-please-config.json" ]; then
        echo -e "${RED}Error: Cannot find CodeMeijin repository${NC}" >&2
        echo "Expected to find release-please-config.json at: $guideline_root/release-please-config.json" >&2
        echo "" >&2
        echo "This script should be run from your repository root with the guideline" >&2
        echo "added as a submodule named 'coding_guideline':" >&2
        echo "  git submodule add <repo-url> coding_guideline" >&2
        echo "  ./coding_guideline/scripts/setup-derivative-repo.sh" >&2
        return 1
    fi
    printf '%s\n' "$guideline_root/release-please-config.json"
}

# Preserve a repository's custom configuration. Commit validation needs this file even without releases.
generate_release_config() {
    local template="$1"
    local package_name="$2"
    local release_type="$3"

    if [ -f "release-please-config.json" ]; then
        echo -e "${YELLOW}⚠ release-please-config.json already exists, skipping${NC}"
        return 0
    fi

    cp "$template" release-please-config.json
    sed_inplace "s/\"codemeijin\"/\"$package_name\"/" "release-please-config.json"
    sed_inplace "s/\"release-type\": \"[^\"]*\"/\"release-type\": \"$release_type\"/" "release-please-config.json"
    echo -e "${GREEN}✓ Created release-please-config.json${NC}"
}

# Seed the root package version for Release Please, preserving any existing manifest.
generate_release_manifest() {
    local current_version="$1"

    if [ -f ".release-please-manifest.json" ]; then
        echo -e "${YELLOW}⚠ .release-please-manifest.json already exists, skipping${NC}"
        return 0
    fi

    echo "{\".\": \"$current_version\"}" > .release-please-manifest.json
    echo -e "${GREEN}✓ Created .release-please-manifest.json with version: $current_version${NC}"
}
