"""Decision table: how ``resolve_callee`` resolves one call name.

Four facts about the name decide the result:

- whether the whole name is a function defined in the same file,
- whether its first segment is a function defined in the same file,
- whether an import binds its first segment,
- whether a module-level class or assignment binds its first segment.

A name without a dot has one segment, so the first two facts are the
same fact for it. That leaves eight rows without a dot and sixteen with
one: twenty-four rows cover every input the four facts can describe.

A fifth fact, whether the calling function binds the first segment,
is not a column. It gives no edge whatever the other facts are, so
``test_function_binding_hides_every_module_name`` states it once over
every row instead of in twenty-four more rows that all expect None.

Each expected value was derived by hand from the rule the rows apply,
not by running ``resolve_callee``:

0. A name the calling function binds, such as a parameter or a local
   variable, hides every module-level name, so the name resolves to
   nothing.
1. A local function outranks an import of the same name.
2. When the first segment of a dotted name is a local function, the
   call reads an attribute of that function object. No function runs
   that the checker can name, so the name resolves to nothing.
3. Otherwise the whole name resolves to a local function, then to an
   import of its first segment, then to nothing.
4. A module-level class or assignment of the first segment hides an
   import of the same name, but not a local function.
"""

import itertools
from typing import NamedTuple

import pytest

from python_quality_analysis.call_graph_edges import resolve_callee
from python_quality_analysis.function_analysis import FunctionInfo

LOCAL_FILE = "m.py"
IMPORTED_FILE = "util.py"
IMPORTED_NAME = "Config"
BASE_NAME = "helper"
DOTTED_NAME = "helper.load"


class DecisionRow(NamedTuple):
    """One combination of the four facts and the result it gives.

    Attributes:
        key: Short name of the situation the row pins.
        is_dotted: The call name has an attribute after its first
        segment.
        is_whole_name_local: The whole name is a function in the same
        file.
        is_first_segment_local: The first segment is a function in the
        same file.
        is_first_segment_imported: An import binds the first segment.
        is_first_segment_bound_at_module: A module-level class or
        assignment binds the first segment.
        expected: The (file_path, function_name) the call resolves to,
        or None.
    """

    key: str
    is_dotted: bool
    is_whole_name_local: bool
    is_first_segment_local: bool
    is_first_segment_imported: bool
    is_first_segment_bound_at_module: bool
    expected: tuple[str, str] | None


DECISION_TABLE: tuple[DecisionRow, ...] = (
    # --- A name without a dot -----------------------------------------
    DecisionRow("unknown_name", False, False, False, False, False, None),
    DecisionRow(
        "imported_function",
        False,
        False,
        False,
        True,
        False,
        (IMPORTED_FILE, IMPORTED_NAME),
    ),
    DecisionRow(
        "local_function",
        False,
        True,
        True,
        False,
        False,
        (LOCAL_FILE, BASE_NAME),
    ),
    # Rule 1: the local definition outranks the import.
    DecisionRow(
        "local_function_outranks_import",
        False,
        True,
        True,
        True,
        False,
        (LOCAL_FILE, BASE_NAME),
    ),
    # Rule 3: ``helper = object()`` binds no function the checker knows.
    DecisionRow("module_binding_only", False, False, False, False, True, None),
    # Rule 4: ``Config()`` after ``class Config`` hides the import.
    DecisionRow(
        "module_binding_hides_imported_function",
        False,
        False,
        False,
        True,
        True,
        None,
    ),
    # Rule 4: ``helper = wrap(helper)`` beside ``def helper``. The
    # checker reads no statement order, so the definition still wins.
    DecisionRow(
        "local_function_and_module_binding",
        False,
        True,
        True,
        False,
        True,
        (LOCAL_FILE, BASE_NAME),
    ),
    DecisionRow(
        "local_function_and_module_binding_outrank_import",
        False,
        True,
        True,
        True,
        True,
        (LOCAL_FILE, BASE_NAME),
    ),
    # --- A dotted name ------------------------------------------------
    DecisionRow("unknown_dotted_name", True, False, False, False, False, None),
    DecisionRow(
        "attribute_of_imported_name",
        True,
        False,
        False,
        True,
        False,
        (IMPORTED_FILE, f"{IMPORTED_NAME}.load"),
    ),
    # Rule 2: ``build.cache_clear()`` and ``settings.get()`` from #707.
    DecisionRow(
        "attribute_of_local_function", True, False, True, False, False, None
    ),
    # Rule 2: the local function hides the import of the same name.
    DecisionRow(
        "local_function_hides_import", True, False, True, True, False, None
    ),
    # Rule 3: a method found by its whole name. A local class also binds
    # its name at module level, so code reaches this row only through
    # its twin below, ``method_of_local_class_beside_module_binding``.
    DecisionRow(
        "method_of_local_class",
        True,
        True,
        False,
        False,
        False,
        (LOCAL_FILE, DOTTED_NAME),
    ),
    # Rules 1 and 3: the local class method outranks the import.
    DecisionRow(
        "method_of_local_class_outranks_import",
        True,
        True,
        False,
        True,
        False,
        (LOCAL_FILE, DOTTED_NAME),
    ),
    # Rule 2: a function nested in ``helper`` is a local variable of
    # ``helper``, never an attribute, so ``helper.load`` misses it.
    DecisionRow("nested_function", True, True, True, False, False, None),
    DecisionRow(
        "nested_function_and_import", True, True, True, True, False, None
    ),
    # Rule 3: ``helper = object()`` then ``helper.load()``.
    DecisionRow(
        "attribute_of_module_binding", True, False, False, False, True, None
    ),
    # Rule 4: ``Config.load()`` on a local class without ``load``, or on
    # a module-level ``Config = object()``; examples 1 and 4 of #734.
    DecisionRow(
        "module_binding_hides_imported_name",
        True,
        False,
        False,
        True,
        True,
        None,
    ),
    # Rule 2 runs before rule 4, so the module binding changes nothing.
    DecisionRow(
        "attribute_of_local_function_beside_module_binding",
        True,
        False,
        True,
        False,
        True,
        None,
    ),
    DecisionRow(
        "local_function_and_module_binding_hide_import",
        True,
        False,
        True,
        True,
        True,
        None,
    ),
    # Rule 3: ``Config.load()`` on a local class that defines ``load``.
    DecisionRow(
        "method_of_local_class_beside_module_binding",
        True,
        True,
        False,
        False,
        True,
        (LOCAL_FILE, DOTTED_NAME),
    ),
    # Rules 1 and 3: ``from util import Config`` then a local
    # ``class Config`` that defines ``load``.
    DecisionRow(
        "method_of_local_class_outranks_hidden_import",
        True,
        True,
        False,
        True,
        True,
        (LOCAL_FILE, DOTTED_NAME),
    ),
    DecisionRow(
        "nested_function_beside_module_binding",
        True,
        True,
        True,
        False,
        True,
        None,
    ),
    DecisionRow(
        "nested_function_module_binding_and_import",
        True,
        True,
        True,
        True,
        True,
        None,
    ),
)


def _function_info(qualified_name: str) -> FunctionInfo:
    return FunctionInfo(
        name=qualified_name.rsplit(".", 1)[-1],
        qualified_name=qualified_name,
        file_path=LOCAL_FILE,
        lineno=1,
        nesting_depth=0,
        is_pure_delegator=False,
        calls=(),
    )


def _local_functions(row: DecisionRow) -> dict[str, FunctionInfo]:
    call_name = DOTTED_NAME if row.is_dotted else BASE_NAME
    names = {
        call_name: row.is_whole_name_local,
        BASE_NAME: row.is_first_segment_local,
    }
    return {
        name: _function_info(name)
        for name, is_local in names.items()
        if is_local
    }


def _imports(row: DecisionRow) -> dict[str, tuple[str, str]]:
    if not row.is_first_segment_imported:
        return {}
    return {BASE_NAME: (IMPORTED_FILE, IMPORTED_NAME)}


def _module_hiding_names(row: DecisionRow) -> frozenset[str]:
    if not row.is_first_segment_bound_at_module:
        return frozenset()
    return frozenset({BASE_NAME})


def _conditions(row: DecisionRow) -> tuple[bool, bool, bool, bool, bool]:
    return (
        row.is_dotted,
        row.is_whole_name_local,
        row.is_first_segment_local,
        row.is_first_segment_imported,
        row.is_first_segment_bound_at_module,
    )


def test_table_holds_every_combination_once() -> None:
    all_combinations = {
        combination
        for combination in itertools.product((False, True), repeat=5)
        if combination[0] or combination[1] == combination[2]
    }
    table_combinations = [_conditions(row) for row in DECISION_TABLE]
    assert sorted(table_combinations) == sorted(all_combinations)


@pytest.mark.parametrize(
    "row", DECISION_TABLE, ids=[row.key for row in DECISION_TABLE]
)
def test_resolve_callee_follows_the_table(row: DecisionRow) -> None:
    call_name = DOTTED_NAME if row.is_dotted else BASE_NAME
    resolved = resolve_callee(
        call_name,
        _local_functions(row),
        _imports(row),
        frozenset(),
        _module_hiding_names(row),
    )
    assert resolved == row.expected


@pytest.mark.parametrize(
    "row", DECISION_TABLE, ids=[row.key for row in DECISION_TABLE]
)
def test_function_binding_hides_every_module_name(row: DecisionRow) -> None:
    # Rule 0: whatever the module binds, a parameter or local variable
    # of the caller named like the first segment is what the call reads.
    call_name = DOTTED_NAME if row.is_dotted else BASE_NAME
    resolved = resolve_callee(
        call_name,
        _local_functions(row),
        _imports(row),
        frozenset({BASE_NAME}),
        _module_hiding_names(row),
    )
    assert resolved is None
