"""Qualified function-key formatting ('path.py::func') used across
detectors."""

from __future__ import annotations

from pathlib import Path

from python_quality_analysis.filesystem_paths import relative_path


def short_name(key: str) -> str:
    """Convert 'path/to/module.py::func' to 'path/to/module.func' for
    display.

    Preserves directory components to disambiguate same-named modules.

    Examples:
        >>> short_name("pkg/mod.py::run")
        'pkg/mod.run'
        >>> short_name("plain_key")
        'plain_key'
    """
    if "::" in key:
        file_part, func_part = key.split("::", 1)
        path = Path(file_part)
        display_path = (
            str(path.parent / path.stem)
            if str(path.parent) != "."
            else path.stem
        )
        return f"{display_path}.{func_part}"
    return key


def make_key(file_path: str, func_name: str, project_root: str) -> str:
    """Build a qualified key like 'relative/path.py::func_name'.

    Example:
        >>> make_key("/proj/pkg/m.py", "fn", "/proj")
        'pkg/m.py::fn'
    """
    return f"{relative_path(file_path, project_root)}::{func_name}"
