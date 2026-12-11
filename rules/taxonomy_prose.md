# Code Smell Taxonomy

Code smells ranked by severity with concrete detection triggers. AI agents should pattern-match against these triggers during code review and generation.

Every smell has a page of its own, named by its ID, so a reader who follows a rule opens only that rule. The tables below link each one.

`uv run python -m rule_documents` generates these pages. Each page's heading and its `**Severity:**`, `**Trigger:**`, `**Threshold:**`, `**Applies to:**` and `**How to fix:**` paragraphs come from `rules/quality_rules.json` and the language files beside it. The rest of the page comes from `rules/taxonomy/SMELL-<ID>_prose.md`, and the text above the tables below comes from `rules/taxonomy_prose.md`. To change a page, edit those files and run the command again.

## Severity Levels

| Level | Meaning | Action |
|-------|---------|--------|
| **CRITICAL** | Never commit code with this smell | Fix immediately before any other work |
| **HIGH** | Reduces maintainability and collaboration | Fix before merging |
| **MEDIUM** | Reduces readability and long-term health | Fix when touching the file |

## Smells

<!-- registry -->
