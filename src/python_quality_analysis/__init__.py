"""Detectors for the quality-guideline smells in Python code.

CLI entry points (also exposed as console scripts, see pyproject.toml):

- ``check_quality`` / ``check-quality`` — all detectors in one run,
  including the ones with no standalone CLI
- ``claude_code_hook`` / ``quality-check-hook`` — Claude Code
  PostToolUse adapter
- ``analyze_call_graph`` / ``analyze-call-graph`` — the detectors that
  read the call graph
- ``statement_counting`` / ``count-statements`` — the statement count
  of each function

``rules/python.json`` lists the rules the detectors check as its
``checked_rules``.
"""
