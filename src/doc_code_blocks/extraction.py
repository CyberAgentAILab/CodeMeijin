"""Turn the Python code blocks of Markdown documents into modules.

pytest-codeblocks parses the documents here, as it does for the run
that ``pytest --codeblocks`` makes. Both checks therefore read the same
blocks, and a block marked ``<!-- pytest-codeblocks:cont -->`` is part
of the block above it in both: mypy checks the chain as one module.

A module's path is the document's path with the line of the block's
opening fence added to the file name, so a mypy error names the block
it is in. Two blocks never share a path: a document path names one
document, and a fence line names one block in it.

Example:
    >>> module_path(Path("docs/principles/README.md"), 12)
    PosixPath('docs/principles/README_L12.py')
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from pytest_codeblocks import CodeBlock, extract_from_buffer

PYTHON_SYNTAX = "python"
# Only an unconditional skip leaves a block out. A ``skipif`` block is
# type-checked whatever its condition, so the check never has to
# evaluate a condition taken from a document.
SKIP_MARK = "pytest.mark.skip"


def document_code_blocks(markdown_path: Path) -> list[CodeBlock]:
    """Read every code block of one Markdown document.

    ``extract_from_buffer`` is the typed half of pytest-codeblocks'
    ``extract_from_file``, which opens the file and returns ``Any``.

    Example:
        >>> import tempfile
        >>> markdown = "```python\\nvalue = 1\\n```\\n"
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     document = Path(directory) / "guide.md"
        ...     _ = document.write_text(markdown)
        ...     [block.code for block in document_code_blocks(document)]
        ['value = 1\\n']
    """
    with markdown_path.open(encoding="utf-8") as markdown_file:
        return extract_from_buffer(markdown_file)


def is_unconditional_skip(mark: str) -> bool:
    """Whether ``mark`` skips its block whatever the conditions are.

    pytest-codeblocks keeps the space before ``-->`` in the mark.

    Example:
        >>> is_unconditional_skip("pytest.mark.skip ")
        True
        >>> is_unconditional_skip("pytest.mark.skip(reason='stub') ")
        True
        >>> is_unconditional_skip("pytest.mark.skipif(True) ")
        False
    """
    mark_call = mark.strip()
    return mark_call == SKIP_MARK or mark_call.startswith(f"{SKIP_MARK}(")


def is_type_checked(block: CodeBlock) -> bool:
    """Whether mypy checks the block: Python, and not skipped.

    Example:
        >>> is_type_checked(CodeBlock("value = 1\\n", 1, "python"))
        True
        >>> is_type_checked(CodeBlock("ls\\n", 1, "bash"))
        False
    """
    is_skipped = any(is_unconditional_skip(mark) for mark in block.marks)
    return block.syntax == PYTHON_SYNTAX and not is_skipped


def module_path(markdown_path: Path, fence_line: int) -> Path:
    """The module path of the block whose fence is on ``fence_line``.

    ``markdown_path`` is relative to the repository root.

    Example:
        >>> module_path(Path("docs/smells/SMELL-H6.md"), 18)
        PosixPath('docs/smells/SMELL-H6_L18.py')
    """
    return markdown_path.with_name(f"{markdown_path.stem}_L{fence_line}.py")


def type_checked_modules(
    repository_root: Path, markdown_paths: Sequence[Path]
) -> dict[Path, str]:
    """Map each module path to the code of its block.

    Example:
        >>> import tempfile
        >>> markdown = "```python\\nvalue = 1\\n```\\n"
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     root = Path(directory)
        ...     document = root / "guide.md"
        ...     _ = document.write_text(markdown)
        ...     type_checked_modules(root, [document])
        {PosixPath('guide_L1.py'): 'value = 1\\n'}
    """
    return {
        module_path(
            markdown_path.relative_to(repository_root), block.lineno
        ): block.code
        for markdown_path in markdown_paths
        for block in document_code_blocks(markdown_path)
        if is_type_checked(block)
    }
