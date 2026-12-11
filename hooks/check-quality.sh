#!/bin/sh
command -v uv >/dev/null 2>&1 || exit 0
if [ -n "${CLAUDE_PLUGIN_DATA:-}" ]; then
  export UV_PROJECT_ENVIRONMENT="$CLAUDE_PLUGIN_DATA/venv"
fi
exec uv run --quiet --no-dev --project "$CLAUDE_PLUGIN_ROOT" \
  python -I -m python_quality_analysis.claude_code_hook
