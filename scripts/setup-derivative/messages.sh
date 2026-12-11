# Usage information
usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Set up automated commit validation and release workflows for your repository.

OPTIONS:
    -t, --type TYPE          Release type: simple, python, node, go, rust (default: simple)
    -p, --package NAME       Package name for releases (default: current directory name)
    -s, --skip-releases      Set up validation without release automation
    -q, --with-python-quality
                             Also add a PR workflow that runs the guideline
                             Python quality detectors over every tracked .py
                             file. Opt-in
                             because not every repository contains Python.
    --configure-github       Apply merge settings and branch rules to origin.
                             Run after merging the generated workflows.
                             Requires gh, jq, and repository admin access.
    -h, --help               Show this help message

EXAMPLES:
    # Simple setup with defaults (documentation project)
    $0

    # Python project with package name and quality gate
    $0 --type python --package my-awesome-package --with-python-quality

    # Node.js project
    $0 --type node --package my-app

    # Validation without release automation
    $0 --skip-releases

    # Apply GitHub settings after merging the generated files
    $0 --configure-github

RELEASE TYPES:
    simple   - Documentation or language-agnostic projects
    python   - Python packages (updates pyproject.toml, setup.py, etc.)
    node     - Node.js/npm packages (updates package.json)
    go       - Go modules (updates version constants)
    rust     - Rust crates (updates Cargo.toml)

    For more types, see: https://github.com/googleapis/release-please#release-types

NOTE: To customize the generated workflow files (e.g., use a fork or specific branch),
      run this script first, then edit .github/workflows/*.yml as needed.
      See docs/git/setup-validation.md for examples.

EOF
}

print_generated_files() {
    echo "The following files have been created:"
    echo "  - .github/workflows/lint-commit.yml"
    echo "  - .github/workflows/validate-branch-name.yml"
    echo "  - .github/workflows/validate-pr-title.yml"
    echo "  - release-please-config.json"
    echo "  - .gitignore (worktree directory)"
    if [ "$SKIP_RELEASES" = false ]; then
        echo "  - .github/workflows/release-please.yml"
        echo "  - .release-please-manifest.json"
    fi
    if [ "$WITH_PYTHON_QUALITY" = true ]; then
        echo "  - .github/workflows/check-python-quality.yml"
    fi
    echo ""
}

print_setup_next_steps() {
    echo -e "${YELLOW}Next steps:${NC}"
    echo "  1. Review the generated files:"
    echo "     git diff"
    echo "     # The files include detailed inline comments explaining everything"
    echo "  2. Commit and push the changes:"
    if [ "$SKIP_RELEASES" = false ]; then
        echo "     git add .github/workflows .gitignore release-please-config.json .release-please-manifest.json"
    else
        echo "     git add .github/workflows .gitignore release-please-config.json"
    fi
    echo "     git commit -m 'chore: add commit and branch name validation'"
    echo "     git push"
    echo "  3. Verify the validation checks on a pull request."
    echo "  4. After merging the generated files, run $0 --configure-github to require the checks."
    echo ""
}

print_setup_summary() {
    echo ""
    echo -e "${GREEN}=== Setup Complete! ===${NC}"
    echo ""
    print_generated_files
    print_setup_next_steps
    if [ "$SKIP_RELEASES" = false ]; then
        echo -e "${YELLOW}Note about version tracking:${NC}"
        echo "  - Current version detected from git tags: $CURRENT_VERSION"
        echo "  - Release Please will use this as the starting point"
        echo "  - Version is tracked in .release-please-manifest.json"
        echo ""
    fi
    echo -e "${YELLOW}Local development:${NC}"
    echo "  Validate your branch commits against the allowed types before pushing"
    echo "  (requires Python 3.10+):"
    echo "  python3 coding_guideline/scripts/validate_commit_messages.py \\"
    echo "    --config release-please-config.json --base origin/main --head HEAD"
    echo ""
    echo "For more information, see:"
    echo "  https://github.com/${GUIDELINE_REPOSITORY}/blob/${GUIDELINE_REF}/docs/git/setup-validation.md"
}
