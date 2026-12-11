#!/bin/bash
# Checks that check-quality works from the built wheel, with no checkout.
#
# Every test job runs from the checkout, where rules/ is always present at
# the repository root, so a wheel that leaves the registry out passes them
# all. This script runs check-quality the way a pip-installed consumer does:
# from the built wheel, in a directory with no source tree.
#
# Usage: ./scripts/check_installed_wheel.sh WORK_DIRECTORY
#   WORK_DIRECTORY must be outside the checkout; the wheel, the venv and the
#   sample files go there. CI passes "$RUNNER_TEMP".

set -euo pipefail

FIXTURES=examples/quality-analysis/smell_c1_oversized_function
COMPLIANT_FIXTURE=compliant_sequential_statements.py
VIOLATION_FIXTURE=violation_sequential_statements.py

build_wheel() {
    local work_directory="$1"
    uv build --wheel --out-dir "$work_directory/dist"
}

# The expected list is the checkout's rules/, not a list typed here, so a
# file added to the registry is expected in the wheel with no edit.
require_registry_in_wheel() {
    local work_directory="$1"
    local expected shipped
    # find, not a glob, so a file in a subdirectory such as rules/taxonomy/
    # is expected too.
    expected=$(cd rules && find . -type f | sed 's|^\./||' | sort)
    shipped=$(unzip -Z1 "$work_directory"/dist/*.whl \
        | sed -n 's|^python_quality_analysis/rules/||p' | sort)
    diff <(echo "$expected") <(echo "$shipped")
}

install_wheel() {
    local work_directory="$1"
    uv venv --python 3.13 "$work_directory/venv"
    uv pip install --python "$work_directory/venv" "$work_directory"/dist/*.whl
}

copy_fixtures() {
    local sample_directory="$1"
    mkdir -p "$sample_directory"
    cp "$FIXTURES/$COMPLIANT_FIXTURE" "$FIXTURES/$VIOLATION_FIXTURE" \
        "$sample_directory"
}

# A crash also exits 1, so the violation run is checked by the smell ID in
# its report, not by its exit status alone. SMELL-C1's limit is read from
# rules/python.json, so the report proves the registry was read.
require_installed_checker_works() {
    local check_quality="$1"
    local sample_directory="$2"
    local report violation_exit=0
    cd "$sample_directory"
    "$check_quality" "$COMPLIANT_FIXTURE"
    # set -e would end the script at the expected exit 1, before the
    # checks below.
    report=$("$check_quality" "$VIOLATION_FIXTURE") || violation_exit=$?
    echo "$report"
    [ "$violation_exit" -eq 1 ]
    grep -q 'SMELL-C1' <<< "$report"
}

main() {
    local work_directory="${1:?usage: $0 WORK_DIRECTORY}"
    # Absolute before the cd below, so a relative argument keeps its meaning.
    mkdir -p "$work_directory"
    work_directory=$(realpath "$work_directory")
    cd "$(dirname "${BASH_SOURCE[0]}")/.."
    build_wheel "$work_directory"
    require_registry_in_wheel "$work_directory"
    install_wheel "$work_directory"
    copy_fixtures "$work_directory/no-checkout"
    require_installed_checker_works \
        "$work_directory/venv/bin/check-quality" "$work_directory/no-checkout"
}

main "$@"
