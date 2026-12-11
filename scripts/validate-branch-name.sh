#!/bin/bash
# Validates branch name format against convention
# See: docs/git/workflow.md#branch-naming-conventions

set -e

# Utility functions (independently useful)
get_branch_types_file() {
    echo "$(dirname "${BASH_SOURCE[0]}")/../config/branch-types.json"
}

require_dependencies() {
    local types_file="$1"
    if ! command -v jq >/dev/null 2>&1; then
        echo "Error: 'jq' is required but not installed (see https://jqlang.github.io/jq/download/)." >&2
        exit 1
    fi
    if [ ! -r "$types_file" ]; then
        echo "Error: branch types file not found or unreadable: $types_file" >&2
        exit 1
    fi
}

validate_branch_types_file() {
    local types_file="$1"
    # Names are interpolated raw into the validation regex, so reject any that
    # are not safe tokens; descriptions are printed in help, so require strings.
    local schema='(.types | type == "array") and (.types | length > 0)
        and all(.types[];
            (.name | type == "string" and test("^[a-z][a-z0-9-]*$"))
            and (.description | type == "string" and length > 0))
        and ((.types | map(.name)) | length == (unique | length))'
    if ! jq -e "$schema" "$types_file" >/dev/null 2>&1; then
        echo "Error: $types_file is malformed: .types must be a non-empty array of {name, description} where each name matches ^[a-z][a-z0-9-]*\$, is unique, and has a non-empty description." >&2
        exit 1
    fi
}

get_validation_pattern() {
    local types_file types
    types_file="$(get_branch_types_file)"
    if ! types=$(jq -r '[.types[].name] | join("|")' "$types_file") || [ -z "$types" ]; then
        echo "Error: failed to read branch types from $types_file." >&2
        exit 1
    fi
    echo "^(${types})\/[0-9]+-[a-z0-9-]+\$"
}

validate_branch_name() {
    local branch_name="$1"
    local pattern=$(get_validation_pattern)
    [[ "$branch_name" =~ $pattern ]]
}

print_validation_help() {
    echo "Branch names must follow the format:"
    echo "  <type>/<issue-number>-<short-description>"
    echo ""
    echo "Valid types:"
    jq -r '.types[] | "  - \(.name): \(.description)"' "$(get_branch_types_file)"
    cat << 'EOF'

Examples:
  ✅ feat/42-user-authentication
  ✅ fix/123-database-connection
  ✅ docs/45-api-documentation
  ✅ ci/58-update-github-actions
  ✅ build/15-migrate-to-vite
  ✅ perf/23-optimize-database-queries
  ✅ milestone/3-flatten-module-hierarchy
  ❌ feature/42-user-auth (wrong type, use 'feat')
  ❌ feat/user-auth (missing issue number)
  ❌ feat/42 (missing description)
  ❌ feat/42-User-Auth (use lowercase with hyphens)

See: docs/git/workflow.md#branch-naming-conventions
EOF
}

# Main orchestrator
main() {
    local branch_name="${1:-}"
    local quiet="${2:-false}"

    if [ -z "$branch_name" ]; then
        echo "Usage: $0 <branch-name> [--quiet]" >&2
        exit 1
    fi

    require_dependencies "$(get_branch_types_file)"
    validate_branch_types_file "$(get_branch_types_file)"

    if validate_branch_name "$branch_name"; then
        [ "$quiet" != "--quiet" ] && echo "✅ Branch name is valid: $branch_name"
        exit 0
    else
        echo "❌ Invalid branch name: $branch_name" >&2
        echo "" >&2
        print_validation_help >&2
        exit 1
    fi
}

main "$@"
