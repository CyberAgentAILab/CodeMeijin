#!/usr/bin/env bash
set -euo pipefail

source_workspace="$(pwd)"
cd "${1:-$source_workspace}"

"$source_workspace/.venv/bin/actionlint"
"$source_workspace/.venv/bin/zizmor" --offline --min-severity medium \
    --config "$source_workspace/.github/zizmor.yml" .
gh actions-lock --verify
