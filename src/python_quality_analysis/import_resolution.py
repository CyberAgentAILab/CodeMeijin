"""Resolve project-internal imports for cross-file call graph
traversal."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Callable


def resolve_imports(
    file_path: str, project_root: str
) -> dict[str, tuple[str, str]]:
    """Map imported names to (resolved_file_path, function_name).

    Only resolves project-internal imports (files that exist on disk).
    Handles both absolute and relative imports (level > 0). Disk-backed
    orchestrator around imports_from_source, which carries the actual
    resolution logic and its doctests.
    """
    source = Path(file_path).read_text(encoding="utf-8")
    root = Path(project_root).resolve()
    file_dir = Path(file_path).resolve().parent
    return imports_from_source(source, file_dir, root, Path.is_file)


def imports_from_source(
    source: str,
    file_dir: Path,
    project_root: Path,
    module_file_exists: Callable[[Path], bool],
) -> dict[str, tuple[str, str]]:
    """Map imported names in source text to (resolved_file_path,
    function_name).

    Pure counterpart of resolve_imports: whether a candidate module file
    "exists" is answered by the injected module_file_exists predicate,
    so the resolution logic works over any universe of files — the real
    filesystem (resolve_imports passes Path.is_file) or an in-memory set
    of sources (see graph_traversal.build_source_cache).

    file_dir and project_root are used as given, without normalization;
    callers that need absolute paths must resolve them first.

    Example:
        >>> from pathlib import Path
        >>> imports_from_source(
        ...     "from util import helper as h\\n", Path("proj"),
        ...     Path("proj"),
        ...     module_file_exists=lambda path: (
        ...         str(path) == "proj/util.py"))
        {'h': ('proj/util.py', 'helper')}
    """
    tree = ast.parse(source)
    mapping: dict[str, tuple[str, str]] = {}
    for node in ast.iter_child_nodes(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        mapping.update(
            _resolve_from_import(
                node, project_root, file_dir, module_file_exists
            )
        )
    return mapping


def _resolve_module_path(
    node: ast.ImportFrom, root: Path, file_dir: Path
) -> Path | None:
    """Resolve an ImportFrom node's module to its directory path.

    For relative imports (level > 0), resolve relative to file_dir.
    For absolute imports (level == 0), resolve relative to project root.

    The result inherits normalization from root/file_dir (used as given,
    like imports_from_source): it is absolute only when those inputs
    are.

    Example:
        >>> import ast
        >>> from pathlib import Path
        >>> node = ast.parse("from pkg import x").body[0]
        >>> str(_resolve_module_path(
        ...     node, Path("/proj"), Path("/proj")))
        '/proj/pkg'
    """
    if node.level:
        return _relative_module_path(node, file_dir)
    if node.module is None:
        return None
    return root / node.module.replace(".", "/")


def _relative_module_path(node: ast.ImportFrom, file_dir: Path) -> Path:
    """Resolve a dotted ``from`` import against the importing file's
    directory.

    One leading dot means that directory itself and each further dot
    climbs one parent, so ``from ...pkg import x`` two directories up. A
    dotted import with no module (``from . import x``) names the
    directory reached.

    Example:
        >>> import ast
        >>> from pathlib import Path
        >>> node = ast.parse("from ...pkg import x").body[0]
        >>> str(_relative_module_path(node, Path("/proj/a/b")))
        '/proj/pkg'
    """
    base = file_dir
    for _ in range((node.level or 0) - 1):
        base = base.parent
    if node.module is None:
        return base
    return base / node.module.replace(".", "/")


def _module_file_candidates(module_path: Path) -> list[Path]:
    """Return the file paths that could implement a module: file or
    package.

    Example:
        >>> from pathlib import Path
        >>> [str(path) for path in _module_file_candidates(
        ...     Path("proj/util"))]
        ['proj/util.py', 'proj/util/__init__.py']
    """
    return [module_path.with_suffix(".py"), module_path / "__init__.py"]


def _resolve_from_import(
    node: ast.ImportFrom,
    root: Path,
    file_dir: Path,
    module_file_exists: Callable[[Path], bool],
) -> dict[str, tuple[str, str]]:
    """Map the names one ImportFrom binds to their (file, original
    name).

    An unresolvable module yields no entries rather than a partial
    mapping, so the caller merges each node's result independently.

    Example:
        >>> import ast
        >>> from pathlib import Path
        >>> node = ast.parse("from util import helper as h").body[0]
        >>> _resolve_from_import(node, Path("proj"), Path("proj"),
        ...     lambda path: str(path) == "proj/util.py")
        {'h': ('proj/util.py', 'helper')}
    """
    module_path = _resolve_module_path(node, root, file_dir)
    if module_path is None:
        return {}
    candidates = _module_file_candidates(module_path)
    resolved_file = next(
        (
            str(candidate)
            for candidate in candidates
            if module_file_exists(candidate)
        ),
        None,
    )
    if resolved_file is None:
        return {}
    return {
        _bound_name(alias): (resolved_file, alias.name)
        for alias in node.names or []
    }


def _bound_name(alias: ast.alias) -> str:
    """The local name an import alias binds: its asname when present.

    Example:
        >>> import ast
        >>> _bound_name(
        ...     ast.parse("from m import f as g").body[0].names[0])
        'g'
    """
    if alias.asname:
        return alias.asname
    return alias.name
