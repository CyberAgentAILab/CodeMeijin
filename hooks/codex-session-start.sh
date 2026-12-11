#!/bin/sh
plugin_root=$(CDPATH='' cd "$(dirname "$0")/.." && pwd) || exit 1
CLAUDE_PLUGIN_ROOT="$plugin_root" sh "$plugin_root/hooks/session-start.sh" || exit
cat <<'INSTRUCTIONS'

Read the applicable language rules before writing or modifying code.
Use apply_patch for Python edits so the quality hook can identify each file.
For Python files changed through other tools, follow the checker instructions
in skills/coding-guideline/SKILL.md in the plugin before finishing.
INSTRUCTIONS
