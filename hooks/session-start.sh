#!/bin/sh
printf 'Coding guideline plugin root: %s\n' "$CLAUDE_PLUGIN_ROOT"
cat "$CLAUDE_PLUGIN_ROOT/hooks/checklist.txt"
if ! command -v uv >/dev/null 2>&1; then
  printf '%s\n' 'uv is unavailable; the automatic Python quality check is off.'
fi
