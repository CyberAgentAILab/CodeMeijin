"""The Markdown documents that restate the rule registry, generated from
it.

``rules/`` states each rule once. Four kinds of document restate the
rules: the shared checklist ``.claude/rules/quality-checklist.md``, one
``.claude/rules/<language>.md`` per language file, one page per smell in
``docs/smells/``, and one page per transformation in
``docs/transformations/``. This package writes all four from the
registry, so no restatement can differ from it.

``python -m rule_documents`` writes the documents, and ``python -m
rule_documents --check`` reports each one that differs from what the
registry generates."""
