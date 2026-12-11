"""Write the Python code blocks of ``docs/`` as modules:
``python -m doc_code_blocks <directory>``."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import tyro

from doc_code_blocks.extraction import type_checked_modules

DOCUMENTS_DIRECTORY = "docs"


@dataclass(frozen=True)
class ExtractionSettings:
    """Write one module per Python code block of ``docs/``."""

    output_directory: tyro.conf.Positional[Path]
    """The directory to write the modules into. It must be empty, so no
    module of an earlier run is type-checked again."""


def write_modules(output_directory: Path, modules: dict[Path, str]) -> None:
    """Write each module into ``output_directory``, which must be empty
    or absent."""
    output_directory.mkdir(parents=True, exist_ok=True)
    if any(output_directory.iterdir()):
        raise SystemExit(f"{output_directory} is not empty.")
    for relative_path, code in modules.items():
        module_file = output_directory / relative_path
        module_file.parent.mkdir(parents=True, exist_ok=True)
        module_file.write_text(code, encoding="utf-8")


def main() -> None:
    """Write the modules of every Markdown document under ``docs/``."""
    settings = tyro.cli(ExtractionSettings)
    repository_root = Path.cwd()
    markdown_paths = sorted(
        (repository_root / DOCUMENTS_DIRECTORY).rglob("*.md")
    )
    modules = type_checked_modules(repository_root, markdown_paths)
    write_modules(settings.output_directory, modules)
    print(f"Wrote {len(modules)} modules to {settings.output_directory}.")


if __name__ == "__main__":
    main()
