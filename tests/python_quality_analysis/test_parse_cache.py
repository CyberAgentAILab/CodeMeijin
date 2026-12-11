"""Tests for the build-then-freeze parse cache in graph_traversal.

Covers the readonly ``ParseCache`` shape, import-closure discovery in
``build_parse_cache``, and the guarantee that a multi-file
``check-quality`` run parses each shared dependency exactly once (no
per-file re-parse).
"""

import dataclasses
from collections import Counter
from pathlib import Path

import pytest

from python_quality_analysis import graph_traversal
from python_quality_analysis.check_quality import collect_all_violations
from python_quality_analysis.filesystem_paths import resolve_path
from python_quality_analysis.function_analysis import (
    FunctionInfo,
    parse_file_functions,
)
from python_quality_analysis.graph_traversal import build_parse_cache
from python_quality_analysis.rule_thresholds import RuleThresholds

SHARED = "def shared_func():\n    return 1\n"
ENTRY_A = (
    "from shared import shared_func\n\ndef a_entry():\n"
    "    return shared_func()\n"
)
ENTRY_B = (
    "from shared import shared_func\n\ndef b_entry():\n"
    "    return shared_func()\n"
)


def _write_project(tmp_path: Path) -> tuple[str, str, str]:
    """Write shared.py plus two entry files importing it; return their
    paths."""
    (tmp_path / "shared.py").write_text(SHARED, encoding="utf-8")
    entry_a = tmp_path / "a.py"
    entry_b = tmp_path / "b.py"
    entry_a.write_text(ENTRY_A, encoding="utf-8")
    entry_b.write_text(ENTRY_B, encoding="utf-8")
    return str(entry_a), str(entry_b), str(tmp_path / "shared.py")


def test_build_parse_cache_discovers_import_closure(tmp_path: Path) -> None:
    entry_a, _, shared = _write_project(tmp_path)
    cache = build_parse_cache([entry_a], str(tmp_path))
    assert "a_entry" in cache.load_functions(resolve_path(entry_a))
    # The dependency is reached through the import, not passed as an
    # entry file.
    assert "shared_func" in cache.load_functions(resolve_path(shared))


def test_parse_cache_returns_empty_for_unknown_path(tmp_path: Path) -> None:
    entry_a, _, _ = _write_project(tmp_path)
    cache = build_parse_cache([entry_a], str(tmp_path))
    assert (
        cache.load_functions(resolve_path(str(tmp_path / "missing.py"))) == {}
    )
    assert cache.load_imports(resolve_path(str(tmp_path / "missing.py"))) == {}


def test_parse_cache_is_frozen() -> None:
    cache = build_parse_cache([], ".")
    with pytest.raises(dataclasses.FrozenInstanceError):
        cache.functions_by_file = {}  # type: ignore[misc]


def test_loaded_functions_are_read_only(tmp_path: Path) -> None:
    entry_a, _, _ = _write_project(tmp_path)
    cache = build_parse_cache([entry_a], str(tmp_path))
    with pytest.raises(TypeError):
        cache.load_functions(resolve_path(entry_a))["injected"] = None  # type: ignore[index]


def test_outer_mapping_is_read_only(tmp_path: Path) -> None:
    entry_a, _, _ = _write_project(tmp_path)
    cache = build_parse_cache([entry_a], str(tmp_path))
    with pytest.raises(TypeError):
        cache.functions_by_file["injected.py"] = {}  # type: ignore[index]


def test_lookups_do_not_re_resolve_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Keys, parsed paths, and import targets are normalized at build
    # time, so a resolved-path lookup must not call resolve_path again
    # on the hot path.
    entry_a, _, shared = _write_project(tmp_path)
    cache = build_parse_cache([entry_a], str(tmp_path))

    def fail_on_resolve(path_string: str) -> str:
        raise AssertionError(
            f"unexpected resolve_path on hot path: {path_string}"
        )

    monkeypatch.setattr(graph_traversal, "resolve_path", fail_on_resolve)
    assert "shared_func" in cache.load_functions(resolve_path(shared))
    assert cache.load_imports(resolve_path(entry_a))["shared_func"][
        0
    ] == resolve_path(shared)


def test_multi_file_run_parses_shared_dependency_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry_a, entry_b, shared = _write_project(tmp_path)
    parses_per_path: Counter[str] = Counter()

    def counting_parse(file_path: str) -> dict[str, FunctionInfo]:
        parses_per_path[resolve_path(file_path)] += 1
        return parse_file_functions(file_path)

    monkeypatch.setattr(
        graph_traversal, "parse_file_functions", counting_parse
    )
    collect_all_violations(
        [entry_a, entry_b], RuleThresholds(15, 3, 5, 3), str(tmp_path), 6
    )

    assert parses_per_path[resolve_path(shared)] == 1
