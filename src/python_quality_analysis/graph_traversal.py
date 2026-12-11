"""Build a call graph by traversing Python function calls from an entry
point.

Resolves cross-file calls via project-internal import resolution.
"""

from __future__ import annotations

import ast
from collections.abc import KeysView, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Callable, NamedTuple

from python_quality_analysis.analysis_budgets import SHIPPED_BUDGETS
from python_quality_analysis.call_graph_edges import resolve_callee
from python_quality_analysis.filesystem_paths import resolve_path
from python_quality_analysis.function_analysis import (
    FunctionInfo,
    functions_from_source,
    parse_file_functions,
)
from python_quality_analysis.function_keys import make_key
from python_quality_analysis.import_resolution import (
    imports_from_source,
    resolve_imports,
)
from python_quality_analysis.name_bindings import module_hiding_names

DEFAULT_MAX_DEPTH = SHIPPED_BUDGETS.max_depth


Edge = tuple[str, str, int]


class CallGraph(NamedTuple):
    """Traversal result: discovered functions and caller→callee edges.

    ``functions`` doubles as the visited set: a key is present exactly
    when that function has been recorded, so cycle detection needs no
    separate set. Callees of functions first reached at the depth limit
    are not traversed, so their subtrees are absent.
    """

    functions: dict[str, FunctionInfo]
    edges: list[Edge]


class _PendingVisit(NamedTuple):
    """A function still to visit, plus the edge that reached it.

    ``arriving_edge`` is None for an entry point, which no call reaches.
    """

    arriving_edge: Edge | None
    file_path: str
    func_name: str
    depth: int


def _arriving_edges(visit: _PendingVisit) -> list[Edge]:
    """The edges a visit adds to the graph: none for an entry point.

    Returning a list keeps the None test out of ``build``, whose loop
    can then extend its edges without a branch.

    Example:
        >>> _arriving_edges(_PendingVisit(None, "a.py", "main", 0))
        []
        >>> edge = ("a.py::main", "a.py::helper", 1)
        >>> _arriving_edges(_PendingVisit(edge, "a.py", "helper", 1))
        [('a.py::main', 'a.py::helper', 1)]
    """
    if visit.arriving_edge is None:
        return []
    return [visit.arriving_edge]


class _TraversalStep(NamedTuple):
    """What one visit contributes: functions to record, visits to
    schedule."""

    recorded: dict[str, FunctionInfo]
    next_visits: list[_PendingVisit]


_EMPTY_FUNCTIONS: Mapping[str, FunctionInfo] = MappingProxyType({})
_EMPTY_IMPORTS: Mapping[str, tuple[str, str]] = MappingProxyType({})


@dataclass(frozen=True)
class ParseCache:
    """Readonly per-run cache of parsed functions, resolved imports and
    the module-level names that hide an import.

    Built once with all data upfront (see ``build_parse_cache`` for disk
    files and ``build_source_cache`` for in-memory sources) and never
    mutated after, so it is SMELL-C3 compliant. The freeze is deep:
    values are stored — and handed back — as read-only mappings whose
    leaf ``FunctionInfo`` records are themselves frozen with tuple
    fields, so a caller cannot mutate cached contents through a returned
    value. A file absent from the cache maps to an empty mapping,
    matching how broken or out-of-scope files are skipped rather than
    treated as fatal. One cache serves a single analysis run; source
    files are assumed not to change during its lifetime.

    Keys, parsed function paths, and import targets are all normalized
    to resolved absolute paths at build time, so the lookups below take
    an already-resolved path and never touch the filesystem on the
    traversal hot path. Use ``resolve_path`` before calling them with a
    raw path.
    """

    functions_by_file: Mapping[str, Mapping[str, FunctionInfo]]
    imports_by_file: Mapping[str, Mapping[str, tuple[str, str]]]
    hiding_names_by_file: Mapping[str, frozenset[str]]

    def load_functions(self, resolved_path: str) -> Mapping[str, FunctionInfo]:
        """Return the parsed functions of a resolved path, or empty if
        unknown."""
        return self.functions_by_file.get(resolved_path, _EMPTY_FUNCTIONS)

    def load_imports(
        self, resolved_path: str
    ) -> Mapping[str, tuple[str, str]]:
        """Return the resolved imports of a resolved path, or empty if
        unknown."""
        return self.imports_by_file.get(resolved_path, _EMPTY_IMPORTS)

    def load_hiding_names(self, resolved_path: str) -> frozenset[str]:
        """Return the module-level names of a resolved path that hide an
        import, or empty if unknown."""
        return self.hiding_names_by_file.get(resolved_path, frozenset())


def _freeze_cache(parsed_by_file: Mapping[str, _FileParse]) -> ParseCache:
    """Freeze per-file parse results into a fully read-only
    ParseCache."""
    return ParseCache(
        MappingProxyType(
            {
                file_path: MappingProxyType(parsed.functions)
                for file_path, parsed in parsed_by_file.items()
            }
        ),
        MappingProxyType(
            {
                file_path: MappingProxyType(parsed.imports)
                for file_path, parsed in parsed_by_file.items()
            }
        ),
        MappingProxyType(
            {
                file_path: parsed.hiding_names
                for file_path, parsed in parsed_by_file.items()
            }
        ),
    )


def _functions_or_empty(file_path: str) -> dict[str, FunctionInfo]:
    """Parse a file's functions; an unreadable/broken file yields {},
    not a raise."""
    try:
        return parse_file_functions(file_path)
    except (SyntaxError, FileNotFoundError, UnicodeDecodeError, OSError):
        return {}


def _resolved_imports_or_empty(
    file_path: str, project_root: str
) -> dict[str, tuple[str, str]]:
    """Resolve a file's imports; an unreadable/broken file yields {},
    not a raise."""
    try:
        return resolve_imports(file_path, project_root)
    except (SyntaxError, FileNotFoundError, UnicodeDecodeError, OSError):
        return {}


def _resolve_import_targets(
    imports: dict[str, tuple[str, str]],
) -> dict[str, tuple[str, str]]:
    """Normalize each import's target file to a resolved absolute path.

    The cache is keyed by resolved paths, so resolving targets once here
    lets ``resolve_callee`` hand ``load_functions`` an already-resolved
    path and skip the per-lookup ``resolve_path`` on the traversal hot
    path.
    """
    return {
        name: (resolve_path(target_file), function_name)
        for name, (target_file, function_name) in imports.items()
    }


def _imported_file_paths(imports: dict[str, tuple[str, str]]) -> list[str]:
    """Return the (already resolved) target file paths a file's imports
    point to."""
    return [target_file for target_file, _ in imports.values()]


class _FileParse(NamedTuple):
    """One file's parse: the functions it defines, the imports it
    resolves and the module-level names that hide an import."""

    functions: dict[str, FunctionInfo]
    imports: dict[str, tuple[str, str]]
    hiding_names: frozenset[str]


def _hiding_names_or_empty(source: str) -> frozenset[str]:
    """The module-level names of a source text that hide an import; a
    broken source yields none instead of raising."""
    try:
        return module_hiding_names(ast.parse(source))
    except SyntaxError:
        return frozenset()


def _file_hiding_names_or_empty(file_path: str) -> frozenset[str]:
    """The module-level names of a file that hide an import; an
    unreadable or broken file yields none instead of raising."""
    try:
        source = Path(file_path).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return frozenset()
    return _hiding_names_or_empty(source)


def _parse_one_file(file_path: str, project_root: str) -> _FileParse:
    """Parse one file's functions and its import targets together.

    The two travel as a pair because the closure walk needs the imports
    to find the next files and the cache needs both.
    """
    imports = _resolve_import_targets(
        _resolved_imports_or_empty(file_path, project_root)
    )
    return _FileParse(
        _functions_or_empty(file_path),
        imports,
        _file_hiding_names_or_empty(file_path),
    )


def _parse_import_closure(
    entry_files: list[str], project_root: str
) -> dict[str, _FileParse]:
    """Parse every file reachable from entry_files through project
    imports.

    The closure is a superset of what any single traversal visits, but
    the traversal logic is unchanged, so the resulting call graph is
    identical; extra entries are simply never looked up.
    """
    parsed_by_file: dict[str, _FileParse] = {}
    frontier = [resolve_path(path) for path in entry_files]
    while frontier:
        file_path = frontier.pop()
        if file_path in parsed_by_file:
            continue
        parsed = _parse_one_file(file_path, project_root)
        parsed_by_file[file_path] = parsed
        frontier.extend(_imported_file_paths(parsed.imports))
    return parsed_by_file


def build_parse_cache(entry_files: list[str], project_root: str) -> ParseCache:
    """Parse every file reachable from the entry files and freeze the
    result.

    Building over the union of all entry files lets one
    ``check-quality`` run share a single cache, so shared dependencies
    are parsed once rather than once per file.
    """
    parsed_by_file = _parse_import_closure(entry_files, project_root)
    return _freeze_cache(parsed_by_file)


def build_source_cache(
    sources: dict[str, str], project_root: str
) -> ParseCache:
    """Parse in-memory source texts and freeze the result as a
    ``ParseCache``.

    Mirrors ``build_parse_cache`` for sources that exist only as strings
    (doctests, unsaved editor buffers), so ``CallGraphBuilder`` can
    traverse them without touching disk. Imports resolve against the
    same ``sources`` mapping; a source that fails to parse maps to empty
    results.
    """
    root = Path(resolve_path(project_root))
    existing_files = {resolve_path(path) for path in sources}

    def module_file_exists(path: Path) -> bool:
        return resolve_path(str(path)) in existing_files

    parsed_by_file = _parse_sources(sources, root, module_file_exists)
    return _freeze_cache(parsed_by_file)


def _parse_sources(
    sources: dict[str, str],
    project_root: Path,
    module_file_exists: Callable[[Path], bool],
) -> dict[str, _FileParse]:
    """Parse each in-memory source, keyed by its resolved path."""
    return {
        resolve_path(path): _parse_one_source(
            source, resolve_path(path), project_root, module_file_exists
        )
        for path, source in sources.items()
    }


def _parse_one_source(
    source: str,
    absolute_path: str,
    project_root: Path,
    module_file_exists: Callable[[Path], bool],
) -> _FileParse:
    """Parse one in-memory source the way ``_parse_one_file`` parses a
    file on disk."""
    imports = _resolve_import_targets(
        _imports_or_empty(
            source,
            Path(absolute_path).parent,
            project_root,
            module_file_exists,
        )
    )
    return _FileParse(
        _parse_source_or_empty(source, absolute_path),
        imports,
        _hiding_names_or_empty(source),
    )


def _parse_source_or_empty(
    source: str, file_path: str
) -> dict[str, FunctionInfo]:
    """Parse a source text's functions; a broken source yields {}
    instead of raising."""
    try:
        return functions_from_source(source, file_path)
    except SyntaxError:
        return {}


def _imports_or_empty(
    source: str,
    file_dir: Path,
    project_root: Path,
    module_file_exists: Callable[[Path], bool],
) -> dict[str, tuple[str, str]]:
    """Resolve a source text's imports; a broken source yields {}
    instead of raising."""
    try:
        return imports_from_source(
            source, file_dir, project_root, module_file_exists
        )
    except SyntaxError:
        return {}


class CallGraphBuilder:
    """Builds call graphs by traversing calls outward from an entry
    point.

    Members are readonly after construction. The injected ``ParseCache``
    holds all parse results upfront and lives as long as the builder,
    which assumes source files do not change during its lifetime — use
    one builder per analysis run. ``build`` keeps the growing graph in
    its own locals and drives an explicit stack, so no traversal state
    is passed to, or mutated by, any helper.

    Build the cache with ``build_parse_cache`` (disk files) or
    ``build_source_cache`` (sources held as strings); see
    build_call_graph_from_sources for in-memory usage examples.
    """

    def __init__(
        self,
        project_root: str,
        max_depth: int,
        cache: ParseCache,
    ) -> None:
        self._project_root = project_root
        self._max_depth = max_depth
        self._cache = cache

    def build(self, entry_file: str, entry_function: str | None) -> CallGraph:
        """Build a call graph starting from the given entry point(s).

        An explicit stack replaces recursion so the traversal state
        lives in locals: nothing is threaded through a mutable argument.
        Popping from the end and pushing children reversed preserves
        source call order during depth-first traversal.
        """
        pending = self._entry_visits(resolve_path(entry_file), entry_function)
        functions: dict[str, FunctionInfo] = {}
        edges: list[Edge] = []
        while pending:
            visit = pending.pop()
            # A shared or recursive callee still has an incoming edge,
            # even when its body must not be traversed again.
            edges.extend(_arriving_edges(visit))
            step = self._step(visit, functions.keys())
            functions.update(step.recorded)
            pending.extend(reversed(step.next_visits))
        return CallGraph(functions=functions, edges=edges)

    def _entry_visits(
        self, entry_file_abs: str, entry_function: str | None
    ) -> list[_PendingVisit]:
        """The initial stack: one visit per entry point, no arriving
        edge."""
        entry_functions = self._cache.load_functions(entry_file_abs)
        start_points = (
            [entry_function]
            if entry_function
            else list(entry_functions.keys())
        )
        return [
            _PendingVisit(None, entry_file_abs, func_name, 0)
            for func_name in reversed(start_points)
        ]

    def _step(
        self, visit: _PendingVisit, visited: KeysView[str]
    ) -> _TraversalStep:
        """What one popped visit records and what it schedules next.

        Reads ``visited`` to skip functions already recorded; it is
        never written here, so the caller stays the only writer of the
        result.
        """
        info = self._cache.load_functions(visit.file_path).get(visit.func_name)
        if info is None:
            return _TraversalStep({}, [])
        key = make_key(visit.file_path, visit.func_name, self._project_root)
        if key in visited:
            return _TraversalStep({}, [])
        if visit.depth >= self._max_depth:
            return _TraversalStep({key: info}, [])
        return _TraversalStep(
            {key: info}, self._callee_visits(info, key, visit)
        )

    def _callee_visits(
        self, info: FunctionInfo, caller_key: str, visit: _PendingVisit
    ) -> list[_PendingVisit]:
        """One pending visit per resolvable callee, each carrying its
        edge."""
        local_functions = self._cache.load_functions(visit.file_path)
        imports = self._cache.load_imports(visit.file_path)
        hiding_names = self._cache.load_hiding_names(visit.file_path)
        resolved_callees = (
            resolve_callee(
                call_name,
                local_functions,
                imports,
                info.bound_names,
                hiding_names,
            )
            for call_name in info.calls
        )
        return [
            self._callee_visit(caller_key, resolved, visit.depth + 1)
            for resolved in resolved_callees
            if resolved is not None
        ]

    def _callee_visit(
        self, caller_key: str, resolved: tuple[str, str], depth: int
    ) -> _PendingVisit:
        """Pair a resolved callee with the caller→callee edge that
        reaches it."""
        callee_file, callee_func = resolved
        callee_key = make_key(callee_file, callee_func, self._project_root)
        edge = (caller_key, callee_key, depth)
        return _PendingVisit(edge, callee_file, callee_func, depth)


def build_call_graph_from_sources(
    sources: dict[str, str],
    entry_file: str,
    entry_function: str | None = None,
    max_depth: int = DEFAULT_MAX_DEPTH,
) -> CallGraph:
    """Build a call graph from in-memory source texts, without touching
    disk.

    ``sources`` maps project-root-relative paths to source code; imports
    are resolved against that same mapping, so cross-file calls work
    exactly as they do for real files.

    Examples:

    A cross-file call is resolved through the import and recorded as an
    edge (edge tuples are (caller, callee, depth)):

    >>> sources = {
    ...     "app.py": (
    ...         "from util import helper\\n\\ndef main():\\n"
    ...         "    return helper()\\n"
    ...     ),
    ...     "util.py": "def helper():\\n    return 1\\n",
    ... }
    >>> graph = build_call_graph_from_sources(sources, "app.py", "main")
    >>> sorted(graph.functions)
    ['app.py::main', 'util.py::helper']
    >>> graph.edges
    [('app.py::main', 'util.py::helper', 1)]

    Mutual recursion is safe: each function is recorded once, and the
    edge back to the already-visited caller is still reported:

    >>> cyclic = {
    ...     "a.py": "def f():\\n    g()\\n\\ndef g():\\n    f()\\n"
    ... }
    >>> graph = build_call_graph_from_sources(cyclic, "a.py", "f")
    >>> sorted(graph.functions)
    ['a.py::f', 'a.py::g']
    >>> graph.edges
    [('a.py::f', 'a.py::g', 1), ('a.py::g', 'a.py::f', 2)]

    Callees of functions first reached at max_depth are not traversed:

    >>> chain = {
    ...     "c.py": (
    ...         "def a():\\n    b()\\n\\ndef b():\\n    c()\\n"
    ...         "\\ndef c():\\n    pass\\n"
    ...     )
    ... }
    >>> graph = build_call_graph_from_sources(
    ...     chain, "c.py", "a", max_depth=1
    ... )
    >>> sorted(graph.functions)
    ['c.py::a', 'c.py::b']
    """
    cache = build_source_cache(sources, project_root=".")
    builder = CallGraphBuilder(".", max_depth, cache=cache)
    return builder.build(entry_file, entry_function)
