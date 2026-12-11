"""Call-graph edge construction and call-name resolution."""

from __future__ import annotations

from collections.abc import Mapping

from python_quality_analysis.function_analysis import FunctionInfo


def build_adjacency(edges: list[tuple[str, str, int]]) -> dict[str, list[str]]:
    """Build caller -> [callees] adjacency dict from edge list.

    Example:
        >>> build_adjacency([("a", "b", 1), ("a", "c", 2)])
        {'a': ['b', 'c']}
    """
    adjacency: dict[str, list[str]] = {}
    for caller, callee, _ in edges:
        adjacency.setdefault(caller, []).append(callee)
    return adjacency


def _resolve_in_file(
    call_name: str, local_functions: Mapping[str, FunctionInfo]
) -> tuple[str, str] | None:
    """Resolve a call name against the functions defined in the same
    file.

    Only the whole dotted name resolves, so ``Config.load`` resolves
    to the method ``Config.load``. ``helper.attribute`` does not resolve
    to ``helper``: it calls an attribute of the function object, such
    as ``cache_clear``, or of a parameter that shadows the name, and
    the body of ``helper`` never runs.

    Example:
        >>> from python_quality_analysis.function_analysis import (
        ...     FunctionInfo)
        >>> local = {"helper": FunctionInfo(
        ...     "helper", "helper", "m.py", 1, 0, False, ())}
        >>> _resolve_in_file("helper", local)
        ('m.py', 'helper')
        >>> _resolve_in_file("helper.attribute", local) is None
        True
    """
    if call_name in local_functions:
        return local_functions[call_name].file_path, call_name
    return None


def _resolve_through_import(
    call_name: str,
    imports: Mapping[str, tuple[str, str]],
    module_hiding_names: frozenset[str],
) -> tuple[str, str] | None:
    """Resolve a call name through the import that binds its base name.

    Whatever follows the base name names something inside the imported
    module, so those attributes are re-appended to the imported name.
    A module-level class or assignment of the base name hides the
    import, so the call resolves to nothing.

    Example:
        >>> imports = {"mod": ("other.py", "mod")}
        >>> _resolve_through_import("mod.helper", imports, frozenset())
        ('other.py', 'mod.helper')
        >>> print(_resolve_through_import(
        ...     "mod.helper", imports, frozenset({"mod"})))
        None
    """
    base_name = call_name.split(".")[0]
    if base_name not in imports or base_name in module_hiding_names:
        return None
    target_file, imported_name = imports[base_name]
    attributes = call_name.split(".")[1:]
    return target_file, ".".join([imported_name, *attributes])


def resolve_callee(
    call_name: str,
    local_functions: Mapping[str, FunctionInfo],
    imports: Mapping[str, tuple[str, str]],
    function_bound_names: frozenset[str],
    module_hiding_names: frozenset[str],
) -> tuple[str, str] | None:
    """Resolve a call name to (file_path, function_name) or None.

    The first segment of the call name decides which binding the call
    reads, from the innermost scope out:

    1. A name the calling function binds, such as a parameter or a
       local variable, hides every module-level name, so the call
       resolves to nothing.
    2. When the first segment of a dotted call is a local function,
       ``helper.load`` reads an attribute of that function object, so it
       resolves to nothing. It reaches neither an import of ``helper``,
       which the local definition hides, nor a function ``load`` nested
       in ``helper``, which is a local variable of ``helper`` and never
       one of its attributes.
    3. A definition in the same file outranks an import of the same
       name.
    4. A module-level class or assignment of the first segment hides an
       import of the same name, so the call resolves to nothing.

    Example:
        >>> from python_quality_analysis.function_analysis import (
        ...     FunctionInfo)
        >>> local = {"helper": FunctionInfo(
        ...     "helper", "helper", "m.py", 1, 0, False, ())}
        >>> resolve_callee(
        ...     "helper", local, {}, frozenset(), frozenset())
        ('m.py', 'helper')
        >>> resolve_callee(
        ...     "helper", local, {}, frozenset({"helper"}), frozenset()
        ... ) is None
        True
        >>> resolve_callee(
        ...     "helper.load", local, {"helper": ("util.py", "Config")},
        ...     frozenset(), frozenset()
        ... ) is None
        True
    """
    base_name, _, attributes = call_name.partition(".")
    if base_name in function_bound_names:
        return None
    if attributes and base_name in local_functions:
        return None
    in_file = _resolve_in_file(call_name, local_functions)
    if in_file is not None:
        return in_file
    return _resolve_through_import(call_name, imports, module_hiding_names)
