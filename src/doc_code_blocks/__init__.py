"""Write the Python code blocks of ``docs/`` as modules, so mypy can
type-check them.

mypy reads only ``.py`` files, so it never sees a code block inside a
Markdown document. ``python -m doc_code_blocks <directory>`` writes one
module per block into the directory, and
``.github/workflows/verify-code-examples.yml`` runs mypy on it."""
