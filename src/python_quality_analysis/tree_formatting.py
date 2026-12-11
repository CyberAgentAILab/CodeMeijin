"""Format call graph results as an indented tree with deduplication."""

from __future__ import annotations

from python_quality_analysis.function_analysis import FunctionInfo
from python_quality_analysis.function_keys import short_name


class TreeFormatter:
    """Formats a call graph as an indented tree with deduplication.

    Members are readonly after construction. The print-order dedup set
    is owned by ``format`` and passed down explicitly, so its mutation
    is confined to a single ``format`` call.
    """

    def __init__(
        self,
        all_functions: dict[str, FunctionInfo],
        adjacency: dict[str, list[str]],
        nesting_threshold: int,
    ) -> None:
        self._all_functions = all_functions
        self._adjacency = adjacency
        self._nesting_threshold = nesting_threshold

    def format(self, roots: list[str]) -> str:
        """Format the given root functions as an indented tree.

        Example:
            >>> from python_quality_analysis import function_analysis
            >>> def fn(key):
            ...     return function_analysis.FunctionInfo(
            ...         key, key, "m.py", 1, 0, False, ())
            >>> main, helper = "m.py::main", "m.py::helper"
            >>> funcs = {main: fn(main), helper: fn(helper)}
            >>> formatter = TreeFormatter(funcs, {main: [helper]}, 3)
            >>> print(formatter.format(["m.py::main"]))
            m.main  (line 1)
              ├── m.helper  (line 1)
        """
        printed: set[str] = set()
        lines = self._format_nodes(roots, 0, set(), printed)
        return "\n".join(lines)

    def _format_node(
        self, key: str, indent: int, ancestors: set[str], printed: set[str]
    ) -> list[str]:
        """Return the output lines for a single node and its
        children."""
        info = self._all_functions.get(key)
        if info is None:
            return []
        children = self._known_callees(key)
        stopping = _stopping_note(
            key, info.lineno, ancestors, printed, bool(children)
        )
        if stopping is not None:
            return [_node_label(key, indent) + stopping]
        return self._format_walked_node(
            key, indent, children, ancestors, printed
        )

    def _format_walked_node(
        self,
        key: str,
        indent: int,
        children: list[str],
        ancestors: set[str],
        printed: set[str],
    ) -> list[str]:
        """Return the lines for a node whose subtree is walked.

        Reached only once per key per ``format`` call, which is what
        makes recording the key in printed here rather than at the call
        site correct: a node the tree stops at is never marked as shown.
        """
        printed.add(key)
        info = self._all_functions[key]
        annotations = _build_annotations(info, self._nesting_threshold)
        node_line = (
            f"{_node_label(key, indent)}  (line {info.lineno}){annotations}"
        )
        child_lines = self._format_nodes(
            children, indent + 1, ancestors | {key}, printed
        )
        return [node_line, *child_lines]

    def _known_callees(self, key: str) -> list[str]:
        """The functions key calls that this graph also has a node
        for."""
        return [
            child
            for child in self._adjacency.get(key, [])
            if child in self._all_functions
        ]

    def _format_nodes(
        self,
        keys: list[str],
        indent: int,
        ancestors: set[str],
        printed: set[str],
    ) -> list[str]:
        """Return the output lines for a list of sibling nodes."""
        lines: list[str] = []
        for key in keys:
            lines.extend(self._format_node(key, indent, ancestors, printed))
        return lines


def _node_label(key: str, indent: int) -> str:
    """The indented, branch-marked short name a node's line opens with.

    A root sits at indent 0 and carries no branch mark, because there is
    no parent line for it to hang from.

    Examples:
        >>> _node_label("m.py::main", 0)
        'm.main'
        >>> _node_label("m.py::helper", 1)
        '  ├── m.helper'
    """
    if indent == 0:
        return short_name(key)
    return ("  " * indent) + "├── " + short_name(key)


def _stopping_note(
    key: str,
    lineno: int,
    ancestors: set[str],
    printed: set[str],
    has_children: bool,
) -> str | None:
    """Why this node's subtree is not walked, as the note to append.

    Returns None when the subtree is walked. A key already on the path
    back to the root would recurse forever, so it stops with no line
    number; a key printed elsewhere stops only if it has children worth
    not repeating.

    Examples:
        >>> _stopping_note("m.py::f", 3, {"m.py::f"}, set(), True)
        '  (recursive)'
        >>> _stopping_note("m.py::f", 3, set(), {"m.py::f"}, True)
        '  (line 3)  ... (see above)'
        >>> seen = {"m.py::f"}
        >>> note = _stopping_note("m.py::f", 3, set(), seen, False)
        >>> note is None
        True
    """
    if key in ancestors:
        return "  (recursive)"
    if key in printed and has_children:
        return f"  (line {lineno})  ... (see above)"
    return None


def find_root_functions(
    all_functions: dict[str, FunctionInfo],
    adjacency: dict[str, list[str]],
    entry_relative_path: str,
    entry_function: str | None,
) -> list[str]:
    """Identify root nodes for the tree (entry points not called by
    others).

    Example:
        >>> from python_quality_analysis import function_analysis
        >>> def fn(key):
        ...     return function_analysis.FunctionInfo(
        ...         key, key, "m.py", 1, 0, False, ())
        >>> funcs = {"m.py::a": fn("m.py::a"), "m.py::b": fn("m.py::b")}
        >>> adjacency = {"m.py::a": ["m.py::b"]}
        >>> find_root_functions(funcs, adjacency, "m.py", None)
        ['m.py::a']
    """
    if entry_function:
        key = f"{entry_relative_path}::{entry_function}"
        return [key] if key in all_functions else []
    called = {c for children in adjacency.values() for c in children}
    prefix = f"{entry_relative_path}::"
    roots = [
        key
        for key in all_functions
        if key.startswith(prefix) and key not in called
    ]
    if not roots:
        roots = [key for key in all_functions if key.startswith(prefix)]
    return roots


def _build_annotations(info: FunctionInfo, nesting_threshold: int) -> str:
    """Build the trailing violation annotation for one tree node (''
    when clean).

    Examples:
        >>> from python_quality_analysis import function_analysis
        >>> def info(depth, delegator):
        ...     return function_analysis.FunctionInfo(
        ...         "f", "f", "m.py", 1, depth, delegator, ())
        >>> _build_annotations(info(4, False), 3)
        '  <- H2: nesting=4'
        >>> _build_annotations(info(0, True), 3)
        '  <- PURE DELEGATOR'
        >>> _build_annotations(info(0, False), 3)
        ''
    """
    parts: list[str] = []
    if info.nesting_depth >= nesting_threshold:
        parts.append(f"H2: nesting={info.nesting_depth}")
    if info.is_pure_delegator:
        parts.append("PURE DELEGATOR")
    if parts:
        return "  <- " + ", ".join(parts)
    return ""
