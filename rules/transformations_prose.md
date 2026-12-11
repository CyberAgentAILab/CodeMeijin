# Transformations

Each transformation is a rewrite, with working before/after code in Python and TypeScript. The **Fixes** column names the rules whose fix it is; a transformation no active rule calls for is still a rewrite worth knowing. Every transformation has a page of its own, so a reader who follows a fix opens only that fix.

`uv run python -m rule_documents` generates these pages. Each page's heading, its `**Trigger:**` paragraph and its `**See smell:**` paragraph come from `rules/quality_rules.json`. The rest of the page comes from `rules/transformations/T<N>_prose.md`, and the text above the table below comes from `rules/transformations_prose.md`. To change a page, edit those files and run the command again.

<!-- registry -->
