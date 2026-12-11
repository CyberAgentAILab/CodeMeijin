<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-C2: retired

SMELL-C2 flagged a `for` loop directly inside another `for` loop, at CRITICAL. It was retired in 9.0.0: measured as facts a reader must hold to know a line runs, a nested loop holds exactly as many as an `if` inside an `if` — two — so [SMELL-H2](SMELL-H2.md) already governs it under one uniform threshold. The ID is not reused; SMELL-C3 and SMELL-C4 keep their numbers.

The rewrite C2 prescribed survives as [T2: Nested Loop Extraction](../transformations/T2.md). It takes a doubly-nested loop from two facts to one, so it remains a real improvement — it is no longer the fix for a violation.
