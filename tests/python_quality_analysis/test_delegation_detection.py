"""Tests for delegation_detection.py (SMELL-C4).

Specification (decided for Milestone 3): a chain is flagged when a real
(non-delegator) function calls into a pure delegator and the traced
chain spans at least 3 nodes — i.e. at least one intermediate pure
delegator. Chains must originate from a non-delegator entry point.

Tests build FunctionInfo/adjacency structures directly (no file I/O),
except the #700, #707 and #734 regressions, which build their call
graphs from in-memory sources.
"""

import pytest

from python_quality_analysis.call_graph_edges import build_adjacency
from python_quality_analysis.delegation_detection import (
    find_delegation_chain_violations,
)
from python_quality_analysis.function_analysis import FunctionInfo
from python_quality_analysis.graph_traversal import (
    CallGraph,
    build_call_graph_from_sources,
)
from python_quality_analysis.report_records import Violation

# The specification above: a chain spans at least three functions.
CHAIN_LIMIT = 3


def _info(key: str, *, delegator: bool = False) -> FunctionInfo:
    """Build a FunctionInfo with only the fields delegation detection
    reads."""
    return FunctionInfo(
        name=key,
        qualified_name=key,
        file_path="m.py",
        lineno=1,
        nesting_depth=0,
        is_pure_delegator=delegator,
        calls=(),
    )


def _located(
    name: str, lineno: int, *, delegator: bool = False
) -> FunctionInfo:
    """Build a FunctionInfo whose qualified_name differs from its
    call-graph key."""
    return FunctionInfo(
        name=name,
        qualified_name=name,
        file_path="pkg/mod.py",
        lineno=lineno,
        nesting_depth=0,
        is_pure_delegator=delegator,
    )


def _chain_violations(
    functions: dict[str, FunctionInfo], adjacency: dict[str, list[str]]
) -> list[Violation]:
    """Every SMELL-C4 violation under the specification's chain
    limit."""
    return find_delegation_chain_violations(functions, adjacency, CHAIN_LIMIT)


def _chain_of(length: int) -> dict[str, FunctionInfo]:
    """A real caller, then pure delegators, then a real endpoint.

    The chain spans ``length`` functions, named f0 to f(length - 1).
    """
    last = length - 1
    return {
        f"f{index}": _info(f"f{index}", delegator=0 < index < last)
        for index in range(length)
    }


def _adjacency_of(length: int) -> dict[str, list[str]]:
    """Each function f(i) calls f(i + 1)."""
    return {f"f{index}": [f"f{index + 1}"] for index in range(length - 1)}


class TestChainLimit:
    """The limit is the registry's ``chain_limit``, not a fixed
    three."""

    def test_a_chain_shorter_than_the_limit_is_not_flagged(self) -> None:
        violations = find_delegation_chain_violations(
            _chain_of(3), _adjacency_of(3), 4
        )
        assert violations == []

    def test_a_chain_as_long_as_the_limit_is_flagged(self) -> None:
        violations = find_delegation_chain_violations(
            _chain_of(4), _adjacency_of(4), 4
        )
        assert [violation.function for violation in violations] == ["f0"]


class TestFindDelegationChainViolations:
    def test_no_delegators_no_violation(self) -> None:
        functions = {"a": _info("a"), "b": _info("b")}
        adjacency = {"a": ["b"]}
        assert _chain_violations(functions, adjacency) == []

    def test_single_intermediate_delegator_is_flagged(self) -> None:
        functions = {
            "a": _info("a"),
            "b": _info("b", delegator=True),
            "c": _info("c"),
        }
        adjacency = {"a": ["b"], "b": ["c"]}
        violations = _chain_violations(functions, adjacency)
        assert len(violations) == 1
        assert violations[0].smell_id == "SMELL-C4"

    def test_two_consecutive_delegators_flagged(self) -> None:
        functions = {
            "a": _info("a"),
            "b": _info("b", delegator=True),
            "c": _info("c", delegator=True),
            "d": _info("d"),
        }
        adjacency = {"a": ["b"], "b": ["c"], "c": ["d"]}
        violations = _chain_violations(functions, adjacency)
        assert len(violations) == 1
        assert "b" in violations[0].details and "c" in violations[0].details

    def test_terminal_delegator_two_node_chain_not_flagged(self) -> None:
        # real -> delegator with no further callees is only 2 nodes: not
        # a chain.
        functions = {"a": _info("a"), "b": _info("b", delegator=True)}
        adjacency = {"a": ["b"]}
        assert _chain_violations(functions, adjacency) == []

    def test_chain_originates_only_from_non_delegator(self) -> None:
        # Every function is a delegator, so no non-delegator entry point
        # exists.
        functions = {
            "b": _info("b", delegator=True),
            "c": _info("c", delegator=True),
            "d": _info("d", delegator=True),
        }
        adjacency = {"b": ["c"], "c": ["d"]}
        assert _chain_violations(functions, adjacency) == []

    def test_terminal_delegator_chain_still_reported(self) -> None:
        # real -> deleg -> deleg (last has no callee): 3 nodes, reported
        # once.
        functions = {
            "a": _info("a"),
            "b": _info("b", delegator=True),
            "c": _info("c", delegator=True),
        }
        adjacency = {"a": ["b"], "b": ["c"]}
        violations = _chain_violations(functions, adjacency)
        assert len(violations) == 1
        assert violations[0].smell_id == "SMELL-C4"

    def test_cycle_terminates_and_reports_once(self) -> None:
        functions = {
            "a": _info("a"),
            "b": _info("b", delegator=True),
            "c": _info("c", delegator=True),
        }
        adjacency = {"a": ["b"], "b": ["c"], "c": ["b"]}
        violations = _chain_violations(functions, adjacency)
        assert len(violations) == 1

    def test_callee_outside_all_functions_is_ignored(self) -> None:
        # 'b' delegates to an unresolved external name absent from
        # all_functions.
        functions = {"a": _info("a"), "b": _info("b", delegator=True)}
        adjacency = {"a": ["b"], "b": ["external"]}
        assert _chain_violations(functions, adjacency) == []

    def test_location_uses_qualified_name_without_duplicating_path(
        self,
    ) -> None:
        # Keys carry the file path ('pkg/mod.py::entry'); location must
        # read from qualified_name so the path appears only once,
        # matching other detectors.
        functions = {
            "pkg/mod.py::entry": _located("entry", 7),
            "pkg/mod.py::middle": _located("middle", 12, delegator=True),
            "pkg/mod.py::leaf": _located("leaf", 18),
        }
        adjacency = {
            "pkg/mod.py::entry": ["pkg/mod.py::middle"],
            "pkg/mod.py::middle": ["pkg/mod.py::leaf"],
        }
        violations = _chain_violations(functions, adjacency)
        assert len(violations) == 1
        assert violations[0].location == "entry  (pkg/mod.py:7)"


# The module from #700: read_setting calls the method Path.read_text,
# not the module function read_text that shares its name.
SETTINGS_LOADER_SOURCE = """\
from pathlib import Path


def read_text(relative_path: str) -> str:
    return Path(relative_path).read_text(encoding="utf-8")


def read_setting(name: str) -> str:
    return (Path("settings") / name).read_text(encoding="utf-8")


def load_settings() -> list[str]:
    return [read_setting("a.txt"), read_setting("b.txt")]
"""


class TestMethodOnComputedReceiver:
    def _graph(self) -> CallGraph:
        sources = {"settings_loader.py": SETTINGS_LOADER_SOURCE}
        return build_call_graph_from_sources(sources, "settings_loader.py")

    def test_no_edge_reaches_the_same_named_module_function(self) -> None:
        caller_callee_pairs = {
            (caller, callee) for caller, callee, _ in self._graph().edges
        }
        assert caller_callee_pairs == {
            (
                "settings_loader.py::load_settings",
                "settings_loader.py::read_setting",
            )
        }

    def test_no_delegation_chain_is_reported(self) -> None:
        graph = self._graph()
        adjacency = build_adjacency(graph.edges)
        violations = _chain_violations(graph.functions, adjacency)
        assert violations == []


# The two modules from #707: a call on an attribute of a name that a
# local function also binds never runs that function's body.
CACHED_TABLE_SOURCE = """\
import functools


@functools.lru_cache
def load_table() -> dict[str, int]:
    return {"a": 1}


def build() -> dict[str, int]:
    return load_table()


def reset_table() -> None:
    build.cache_clear()


def refresh() -> None:
    reset_table()
    print("refreshed")
"""

SHADOWING_PARAMETER_SOURCE = """\
def parse_settings() -> dict[str, str]:
    data = {"a": "1"}
    data["b"] = "2"
    return data


def settings() -> dict[str, str]:
    return parse_settings()


def lookup(settings: dict[str, str]) -> str | None:
    return settings.get("a")


def main() -> None:
    value = lookup({"a": "x"})
    print(value)
"""

# The exact match the fix keeps: a method of a local class.
LOCAL_CLASS_METHOD_SOURCE = """\
class Config:
    @staticmethod
    def load() -> dict[str, str]:
        return {"a": "1"}


def configure() -> dict[str, str]:
    return Config.load()
"""


# A local function hides an import of the same name, so the attribute
# call reaches neither the function body nor the imported class.
SHADOWED_IMPORT_SOURCES = {
    "main.py": """\
from util import Config as helper


def helper() -> int:
    return 1


def caller() -> int:
    return helper.load()
""",
    "util.py": """\
class Config:
    @staticmethod
    def load() -> int:
        return 2
""",
}


def _edges_of(file_name: str, source: str) -> set[tuple[str, str]]:
    graph = build_call_graph_from_sources({file_name: source}, file_name)
    return {(caller, callee) for caller, callee, _ in graph.edges}


def _violations_of(file_name: str, source: str) -> list[Violation]:
    graph = build_call_graph_from_sources({file_name: source}, file_name)
    adjacency = build_adjacency(graph.edges)
    return _chain_violations(graph.functions, adjacency)


class TestAttributeOfLocalFunctionName:
    def test_cache_clear_adds_no_edge_to_the_function(self) -> None:
        edges = _edges_of("cached_table.py", CACHED_TABLE_SOURCE)
        assert (
            "cached_table.py::reset_table",
            "cached_table.py::build",
        ) not in edges

    def test_cache_clear_reports_no_delegation_chain(self) -> None:
        assert _violations_of("cached_table.py", CACHED_TABLE_SOURCE) == []

    def test_shadowing_parameter_adds_no_edge_to_the_function(self) -> None:
        edges = _edges_of("shadowing.py", SHADOWING_PARAMETER_SOURCE)
        assert ("shadowing.py::lookup", "shadowing.py::settings") not in edges

    def test_shadowing_parameter_reports_no_delegation_chain(self) -> None:
        assert _violations_of("shadowing.py", SHADOWING_PARAMETER_SOURCE) == []

    def test_method_of_local_class_still_links(self) -> None:
        edges = _edges_of("config.py", LOCAL_CLASS_METHOD_SOURCE)
        assert edges == {("config.py::configure", "config.py::Config.load")}

    def test_local_function_hides_import_of_same_name(self) -> None:
        graph = build_call_graph_from_sources(
            SHADOWED_IMPORT_SOURCES, "main.py"
        )
        assert graph.edges == []


# The module every #734 example imports from.
HIDDEN_NAME_UTIL_SOURCE = """\
class Config:
    @staticmethod
    def load() -> int:
        return 2


def settings() -> dict[str, str]:
    return {}
"""

# Each example of #734: a binding hides a module-level name, so the call
# reads that binding and no function the checker can name runs.
HIDING_BINDING_SOURCES = {
    "local_class_hides_import": """\
from util import Config


class Config:
    pass


def caller() -> int:
    return Config.load()
""",
    "parameter_hides_import": """\
from util import settings


def caller(settings: dict[str, str]) -> str | None:
    return settings.get("a")
""",
    "local_variable_hides_import": """\
from util import Config


def caller() -> int:
    Config = object()
    return Config.load()
""",
    "module_variable_hides_import": """\
from util import Config

Config = object()


def caller() -> int:
    return Config.load()
""",
    "parameter_hides_local_function": """\
def helper() -> int:
    return 1


def caller(helper: object) -> int:
    return helper()
""",
    "outer_parameter_hides_import_in_nested_function": """\
from util import settings


def caller(settings: dict[str, str]) -> object:
    def read() -> str | None:
        return settings.get("a")

    return read
""",
    # ``global`` in the nested function leaves the outer local in place.
    "global_in_nested_function_keeps_outer_local": """\
from util import Config


def caller() -> int:
    Config = object()

    def reset() -> None:
        global Config
        Config = None

    return Config.load()
""",
}

# Bindings that hide nothing the call reads, so the import still links.
VISIBLE_IMPORT_SOURCES = {
    "unhidden_import": """\
from util import Config


def caller() -> int:
    return Config.load()
""",
    # A method does not see the names of its class body.
    "class_attribute_hides_nothing_in_method": """\
from util import Config


class Holder:
    Config = 1

    def caller(self) -> int:
        return Config.load()
""",
    # ``global`` makes the assignment rebind the import, not hide it.
    "global_declaration_hides_nothing": """\
from util import Config


def caller() -> int:
    global Config
    Config = Config
    return Config.load()
""",
    # A default runs in the enclosing scope, so the lambda parameter
    # binds nothing in ``caller``.
    "lambda_in_default_hides_nothing": """\
from util import Config


def caller(key: object = lambda Config: Config) -> int:
    return Config.load()
""",
    # A comprehension target binds in the comprehension's own scope.
    "module_comprehension_target_hides_nothing": """\
from util import Config

NAMES = [Config for Config in ("a", "b")]


def caller() -> int:
    return Config.load()
""",
}


def _edge_targets(main_source: str) -> set[str]:
    sources = {"main.py": main_source, "util.py": HIDDEN_NAME_UTIL_SOURCE}
    graph = build_call_graph_from_sources(sources, "main.py")
    return {callee for _, callee, _ in graph.edges}


class TestBindingHidesModuleName:
    @pytest.mark.parametrize(
        "source",
        HIDING_BINDING_SOURCES.values(),
        ids=HIDING_BINDING_SOURCES.keys(),
    )
    def test_hiding_binding_adds_no_edge(self, source: str) -> None:
        assert _edge_targets(source) == set()

    @pytest.mark.parametrize(
        "source",
        VISIBLE_IMPORT_SOURCES.values(),
        ids=VISIBLE_IMPORT_SOURCES.keys(),
    )
    def test_visible_import_still_links(self, source: str) -> None:
        assert _edge_targets(source) == {"util.py::Config.load"}
