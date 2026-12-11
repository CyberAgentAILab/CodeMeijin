#!/usr/bin/env bash
# The step script of action.yml, kept in a file of its own so a test can run
# it with the same environment the action gives it. action.yml passes every
# input through the environment, so this file contains no ${{ }} expression.
#
# Environment:
#   EXCLUDE_PATHS      globs to leave unchecked, one per line
#   LANGUAGE_FILE      the language file passed with --config; empty uses the
#                      shipped rules/python.json
#   REPORT_PATH        where to write the JSON report; empty writes no file
#   FAIL_ON_VIOLATION  'true' or 'false'
#   GITHUB_ACTION_PATH this action's directory
#   GITHUB_WORKSPACE   the caller's checkout
set -euo pipefail

# Any other value is an error rather than a truthy or falsy guess: a typo such
# as 'False' or 'no' would otherwise pick one of two opposite verdicts without
# saying which.
case "$FAIL_ON_VIOLATION" in
  true | false) ;;
  *)
    echo "error: fail-on-violation is '$FAIL_ON_VIOLATION'; write 'true' or 'false'." >&2
    exit 2
    ;;
esac

# The whole repository, not the pull request's diff. SMELL-C4 chains are
# reported at their entry point, which can sit in a file the pull
# request never touched, so a diff-only run misses the violation the
# diff itself introduced. This also matches the scope flake8 and
# mypy --strict already use.
#
# git ls-files reads the index of the current checkout and never
# reaches into history, so actions/checkout's default shallow clone
# lists every tracked file and no fetch-depth is needed.
mapfile -t tracked_files < <(git ls-files '*.py')
if [ "${#tracked_files[@]}" -eq 0 ]; then
  echo "No tracked Python files in this repository; nothing to check."
  # The same document the checker writes for a clean run, so a caller's
  # script can read the file without first testing that it exists.
  if [ -n "$REPORT_PATH" ]; then
    printf '{\n  "violations": []\n}\n' > "$REPORT_PATH"
  fi
  exit 0
fi

checker_args=(--project-root "$GITHUB_WORKSPACE")

# One --exclude per non-blank line, so a caller writes the globs the
# way GitHub's own paths-ignore is written rather than packing them
# into a delimited string.
while IFS= read -r exclude_pattern; do
  [ -n "$exclude_pattern" ] || continue
  checker_args+=(--exclude "$exclude_pattern")
done <<< "$EXCLUDE_PATHS"

if [ -n "$LANGUAGE_FILE" ]; then
  checker_args+=(--config "$LANGUAGE_FILE")
fi

if [ -n "$REPORT_PATH" ]; then
  checker_args+=(--format json)
fi

# Every option goes before the "--", and the file list after it, so a
# tracked path that begins with a dash is read as a path rather than as
# an unknown flag. git allows such a filename and would list it here;
# without the separator the run dies on a tyro parse error instead of
# checking the file. The order matters both ways: everything after "--"
# is positional, so an option placed after the file list would be read
# as a filename.
checker_args+=(-- "${tracked_files[@]}")

echo "Checking ${#tracked_files[@]} tracked Python file(s)."

# GITHUB_ACTION_PATH is this action's directory inside the repository
# copy GitHub downloads when resolving the action, so the guideline
# project root — the pyproject.toml and uv.lock that pin the checker —
# is three levels up regardless of which repository runs the workflow.
# Relative paths in checker_args stay relative to GITHUB_WORKSPACE,
# which uv does not change.
#
# --frozen installs exactly that bundled uv.lock instead of re-resolving
# it, and --no-dev leaves out the test and docs groups the checker never
# imports.
checker_status=0
if [ -n "$REPORT_PATH" ]; then
  # One run, not a text run for the log and a JSON run for the file: the
  # checker indents its JSON, so the file printed to the log reads as well.
  uv run --frozen --no-dev \
    --project "$GITHUB_ACTION_PATH/../../.." \
    check-quality "${checker_args[@]}" > "$REPORT_PATH" || checker_status=$?
  # A redirection, not an argument: cat would read a path such as
  # '-quality.json' as an option, and '-' as standard input.
  cat < "$REPORT_PATH"
else
  uv run --frozen --no-dev \
    --project "$GITHUB_ACTION_PATH/../../.." \
    check-quality "${checker_args[@]}" || checker_status=$?
fi

# Preserve checker failures that leave the caller without a report,
# such as an incompatible language file.
if [ "$checker_status" -eq 1 ] && [ "$FAIL_ON_VIOLATION" = false ]; then
  echo "Violations found; fail-on-violation is 'false', so the caller decides the verdict."
  exit 0
fi
exit "$checker_status"
