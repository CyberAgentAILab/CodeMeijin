#!/bin/sh
command -v uv >/dev/null 2>&1 || exit 0
plugin_root=$(CDPATH='' cd "$(dirname "$0")/.." && pwd) || exit 1
: "${PLUGIN_DATA:?Codex must provide the installed plugin data directory}"
export UV_PROJECT_ENVIRONMENT="$PLUGIN_DATA/venv"
# A workspace can contain a package with the same name as the installed hook.
exec uv run --quiet --locked --no-dev --project "$plugin_root" \
    python -I -m python_quality_analysis.codex_hook
