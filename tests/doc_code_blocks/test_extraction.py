"""Which code blocks of a Markdown document become modules for mypy.

The type check reads the same blocks that ``pytest --codeblocks`` runs.
A block marked ``<!-- pytest-codeblocks:cont -->`` joins the preceding
block. The type check skips blocks marked ``<!-- pytest.mark.skip -->``
and keeps blocks marked ``pytest.mark.skipif``. It skips every block in
a file starting with ``<!--pytest-codeblocks:skipfile-->``.
"""

import subprocess
import sys
from pathlib import Path

import pytest

from doc_code_blocks.extraction import type_checked_modules

FENCE = "```"


def python_block(code: str) -> str:
    """A fenced Python block holding ``code``."""
    return f"{FENCE}python\n{code}{FENCE}\n"


def modules_of(tmp_path: Path, markdown: str) -> dict[Path, str]:
    """The modules of one document named ``guide.md``."""
    document = tmp_path / "guide.md"
    document.write_text(markdown, encoding="utf-8")
    return type_checked_modules(tmp_path, [document])


def test_a_continued_block_joins_the_block_above_it(tmp_path: Path) -> None:
    markdown = (
        python_block("value = 1\n")
        + "\n<!-- pytest-codeblocks:cont -->\n"
        + python_block("assert value == 1\n")
    )

    assert modules_of(tmp_path, markdown) == {
        Path("guide_L1.py"): "value = 1\nassert value == 1\n"
    }


def test_a_skipped_block_is_left_out(tmp_path: Path) -> None:
    markdown = (
        "<!-- pytest.mark.skip -->\n"
        + python_block("undefined_name\n")
        + "\n"
        + python_block("value = 1\n")
    )

    # Lines 1-4 are the marker and the skipped block, line 5 is blank,
    # and line 6 opens the block that remains.
    assert modules_of(tmp_path, markdown) == {
        Path("guide_L6.py"): "value = 1\n"
    }


@pytest.mark.parametrize("condition", ["True", "False"])
def test_a_conditionally_skipped_block_stays(
    tmp_path: Path, condition: str
) -> None:
    markdown = (
        f"<!-- pytest.mark.skipif({condition}, reason='x') -->\n"
        + python_block("value = 1\n")
    )

    assert modules_of(tmp_path, markdown) == {
        Path("guide_L2.py"): "value = 1\n"
    }


def test_a_skipped_file_has_no_module(tmp_path: Path) -> None:
    markdown = "<!--pytest-codeblocks:skipfile-->\n" + python_block(
        "value = 1\n"
    )

    assert modules_of(tmp_path, markdown) == {}


def test_a_block_in_another_language_is_left_out(tmp_path: Path) -> None:
    markdown = f"{FENCE}bash\nls\n{FENCE}\n"

    assert modules_of(tmp_path, markdown) == {}


def test_a_module_path_mirrors_the_document_path(tmp_path: Path) -> None:
    document = tmp_path / "docs" / "smells" / "SMELL-H6.md"
    document.parent.mkdir(parents=True)
    document.write_text(python_block("value = 1\n"), encoding="utf-8")

    modules = type_checked_modules(tmp_path, [document])

    assert list(modules) == [Path("docs/smells/SMELL-H6_L1.py")]


def test_documents_whose_paths_differ_keep_both_modules(
    tmp_path: Path,
) -> None:
    # A flat name joined with "_" maps both documents to
    # docs_new_guide_L1.py.
    documents = [
        tmp_path / "docs" / "new_guide.md",
        tmp_path / "docs" / "new" / "guide.md",
    ]
    for document in documents:
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text(python_block("value = 1\n"), encoding="utf-8")

    modules = type_checked_modules(tmp_path, documents)

    assert set(modules) == {
        Path("docs/new_guide_L1.py"),
        Path("docs/new/guide_L1.py"),
    }


def test_a_non_empty_output_directory_is_refused(tmp_path: Path) -> None:
    # A module left from an earlier run would be type-checked again,
    # though its block may no longer exist.
    (tmp_path / "stale_L1.py").write_text("value = 1\n", encoding="utf-8")

    completed = subprocess.run(
        [sys.executable, "-m", "doc_code_blocks", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode != 0
    assert "is not empty" in completed.stderr
