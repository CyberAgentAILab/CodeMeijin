"""Decision table: SMELL-C1 counts derived by hand from the written
rule.

Each row below holds the source of one function, the count a reader
arrives at by applying the rule in ``spec/statement_count.py`` to that
function, and the derivation -- which clause of the rule produces which
addend. Every number here was worked out by reading the rule and adding
up its clauses. None was obtained by running the counter, the reference
model, or any other program, so a row that disagrees with the code is a
finding about the code rather than a number to be edited.

The suite already checks the rule *relationally*. The laws in
``test_statement_count_properties.py`` say that reformatting a function
does not change its count and that extracting a helper moves load rather
than removing it; ``test_statement_count_differential.py`` says the
implementation and the reference model report the same number. Both
compare one artefact against another, so neither can catch an error the
two share: a clause the model states wrongly and the implementation
copies faithfully satisfies every law and every comparison. An absolute
count derived outside both is the only check that can fail there, which
is why every row is asserted against the implementation *and* the model.

The rule, in the three sentences the rows apply:

1. One addend is one step -- one statement the reader walks -- and a
   compound statement is one addend of its own plus everything its
   clauses hold.
2. Prose -- a plain string literal and nothing else -- costs nothing,
   wherever it sits, because prose is a constant.
3. A nested definition costs one, whatever its body does.
"""

import ast
from textwrap import dedent
from typing import NamedTuple

import pytest

from python_quality_analysis.statement_counting import (
    count_function_statements,
)
from spec.statement_count import count_of_function


class DecisionRow(NamedTuple):
    """One function, its hand-derived count, and how that count was got.

    Attributes:
        key: Short name of the shape the row pins.
        source: Source of the single function the row measures.
        expected: The count derived by hand from the rule.
        derivation: The addends, each labelled with the clause behind
        it.
    """

    key: str
    source: str
    expected: int
    derivation: str


def decision_row(
    key: str, source: str, expected: int, derivation: str
) -> DecisionRow:
    """Return one row, with the indentation of its source removed.

    Example:
        >>> row = decision_row(
        ...     "only_pass", "    x = 1\\n", 1, "1 (assign)")
        >>> row.source
        'x = 1\\n'
    """
    return DecisionRow(key, dedent(source), expected, derivation)


DECISION_TABLE: tuple[DecisionRow, ...] = (
    # --- Compound statements ------------------------------------------
    decision_row(
        "if_body_only",
        """
        def gate(ready):
            if ready:
                return 1
        """,
        2,
        "1 (if) + 1 (return in its body) = 2",
    ),
    decision_row(
        "if_with_else",
        """
        def gate(ready):
            if ready:
                return 1
            else:
                return 0
        """,
        3,
        "1 (if) + 1 (body) + 1 (else body); else opens a clause, not a "
        "step = 3",
    ),
    decision_row(
        "if_elif_else",
        """
        def label(first, second):
            if first:
                return 'a'
            elif second:
                return 'b'
            else:
                return 'c'
        """,
        5,
        "1 (if) + 1 (body) + 1 (the elif, a nested if) + 1 (its body) "
        "+ 1 (else body) = 5",
    ),
    decision_row(
        "elif_chain_of_three",
        """
        def label(first, second, third):
            if first:
                return 1
            elif second:
                return 2
            elif third:
                return 3
            return 0
        """,
        7,
        "3 (one if per elif link) + 3 (their bodies) + 1 (trailing "
        "return) = 7",
    ),
    decision_row(
        "for_body_only",
        """
        def announce(rows):
            for row in rows:
                print(row)
        """,
        2,
        "1 (for) + 1 (print) = 2",
    ),
    decision_row(
        "for_with_else",
        """
        def first_row(rows):
            for row in rows:
                break
            else:
                return None
        """,
        3,
        "1 (for) + 1 (break) + 1 (else body); the loop else is a clause = 3",
    ),
    decision_row(
        "while_body_only",
        """
        def drain(queue):
            while queue:
                queue.pop()
        """,
        2,
        "1 (while) + 1 (pop) = 2",
    ),
    decision_row(
        "while_with_else",
        """
        def drain(queue):
            while queue:
                queue.pop()
            else:
                print('drained')
        """,
        3,
        "1 (while) + 1 (pop) + 1 (else body) = 3",
    ),
    decision_row(
        "with_single_item",
        """
        def read(path):
            with open(path) as handle:
                return handle.read()
        """,
        2,
        "1 (with) + 1 (return) = 2",
    ),
    decision_row(
        "with_two_items",
        """
        def copy(source, target):
            with open(source) as reader, open(target) as writer:
                writer.write(reader.read())
        """,
        2,
        "1 (one with statement, however many items) + 1 (write) = 2",
    ),
    decision_row(
        "try_with_except",
        """
        def read(path):
            try:
                return open(path).read()
            except OSError:
                return ''
        """,
        3,
        "1 (try) + 1 (try body) + 1 (handler body); except is not a "
        "statement = 3",
    ),
    decision_row(
        "try_with_except_and_else",
        """
        def read(path):
            try:
                handle = open(path)
            except OSError:
                return ''
            else:
                return handle.read()
        """,
        4,
        "1 (try) + 1 (assignment) + 1 (handler body) + 1 (else body) = 4",
    ),
    decision_row(
        "try_with_finally",
        """
        def read(path):
            try:
                return open(path).read()
            finally:
                print('done')
        """,
        3,
        "1 (try) + 1 (try body) + 1 (finally body) = 3",
    ),
    decision_row(
        "try_with_except_else_and_finally",
        """
        def read(path):
            try:
                handle = open(path)
            except OSError:
                return ''
            else:
                return handle.read()
            finally:
                print('done')
        """,
        5,
        "1 (try) + 1 (assignment) + 1 (handler) + 1 (else) + 1 (finally) = 5",
    ),
    decision_row(
        "match_with_two_cases",
        """
        def route(command):
            match command:
                case 'send':
                    return 1
                case 'drop':
                    return 0
        """,
        3,
        "1 (match) + 1 + 1 (the two case bodies); a case header charges "
        "nothing = 3",
    ),
    decision_row(
        "match_with_guard_and_wildcard",
        """
        def route(command, verbose):
            match command:
                case str() if verbose:
                    return command
                case _:
                    return None
        """,
        3,
        "1 (match) + 1 + 1 (case bodies); a guard is an expression, a "
        "wildcard a pattern = 3",
    ),
    decision_row(
        "match_with_six_cases",
        """
        def route(command):
            match command:
                case 'send':
                    return 1
                case 'drop':
                    return 2
                case 'hold':
                    return 3
                case 'retry':
                    return 4
                case 'stop':
                    return 5
                case _:
                    return 0
        """,
        7,
        "1 (match) + 6 (one per case body) = 7",
    ),
    # --- Nested definitions -------------------------------------------
    decision_row(
        "nested_def",
        """
        def outer(value):
            def inner(other):
                return other + 1
            return inner(value)
        """,
        2,
        "1 (nested def, its body discharged by its name) + 1 (return) = 2",
    ),
    decision_row(
        "nested_def_with_a_long_body",
        """
        def outer(value):
            def inner(other):
                first = other + 1
                second = first * 2
                if second:
                    return second
                return 0
            return inner(value)
        """,
        2,
        "1 (nested def, whatever its body does) + 1 (return) = 2",
    ),
    decision_row(
        "nested_async_def",
        """
        def outer():
            async def inner():
                await sleep(1)
            return inner
        """,
        2,
        "1 (nested async def is a definition) + 1 (return) = 2",
    ),
    decision_row(
        "nested_class",
        """
        def outer():
            class Holder:
                limit = 3

                def read(self):
                    return self.limit
            return Holder
        """,
        2,
        "1 (nested class is a definition; its body is discharged) + 1 "
        "(return) = 2",
    ),
    decision_row(
        "decorated_nested_def",
        """
        def outer(cache):
            @cache
            def inner(value):
                return value
            return inner
        """,
        2,
        "1 (nested def; a decorator is an expression on it, not a "
        "statement) + 1 (return) = 2",
    ),
    decision_row(
        "lambda_bound_to_a_name",
        """
        def outer():
            square = lambda value: value * value
            return square
        """,
        2,
        "1 (assignment; a lambda is an expression, not a definition "
        "statement) + 1 (return) = 2",
    ),
    decision_row(
        "nested_def_three_levels_down",
        """
        def outer(rows):
            for row in rows:
                if row:
                    def inner(value):
                        return value
                    print(inner(row))
        """,
        4,
        "1 (for) + 1 (if) + 1 (nested def) + 1 (print) = 4",
    ),
    # --- Prose --------------------------------------------------------
    decision_row(
        "docstring_only",
        """
        def describe():
            'Return nothing.'
        """,
        0,
        "0; the only statement is prose, and prose costs nothing",
    ),
    decision_row(
        "docstring_then_pass",
        """
        def describe():
            'Return nothing.'
            pass
        """,
        1,
        "0 (prose) + 1 (pass) = 1",
    ),
    decision_row(
        "pass_only",
        """
        def describe():
            pass
        """,
        1,
        "1 (pass is a statement) = 1",
    ),
    decision_row(
        "bare_string_after_a_statement",
        """
        def describe(value):
            total = value + 1
            'A note in the middle.'
            return total
        """,
        2,
        "1 (assignment) + 0 (prose, wherever it sits -- no positional "
        "test) + 1 (return) = 2",
    ),
    decision_row(
        "multiline_bare_string",
        """
        def describe():
            '''
            Several lines
            of prose.
            '''
            return 1
        """,
        1,
        "0 (one prose statement, however many lines it spans) + 1 "
        "(return) = 1",
    ),
    decision_row(
        "fstring_as_a_statement",
        """
        def describe(name):
            f'{name} was seen'
            return name
        """,
        2,
        "1 (prose is a constant, and an f-string computes its text, so it "
        "is a step) + 1 (return) = 2",
    ),
    decision_row(
        "fstring_interpolating_nothing",
        """
        def describe():
            f'a note'
            return 1
        """,
        2,
        "1 (an f-string computes its text even with nothing to interpolate; "
        "a reader establishes that only by reading it) + 1 (return) = 2",
    ),
    decision_row(
        "string_as_an_operand",
        """
        def describe():
            label = 'total'
            return label
        """,
        2,
        "1 (assignment; a string that is used is an operand of a step) "
        "+ 1 (return) = 2",
    ),
    decision_row(
        "implicitly_concatenated_bare_string",
        """
        def describe():
            ('one part '
             'and another')
            return 1
        """,
        1,
        "0 (adjacent literals are one string literal, so still prose) "
        "+ 1 (return) = 1",
    ),
    decision_row(
        "prose_inside_a_clause",
        """
        def check(ready):
            if ready:
                'Prose sits here too.'
                return 1
            return 0
        """,
        3,
        "1 (if) + 0 (prose in the clause body) + 1 (return) + 1 "
        "(trailing return) = 3",
    ),
    # --- What a physical-line count charged for and this does not -----
    decision_row(
        "call_wrapped_across_lines",
        """
        def report(name, total, limit):
            raise ValueError(
                f'{name} reported {total}, '
                f'which is over the limit of {limit}'
            )
        """,
        1,
        "1 (one raise; the wrapping and the closing delimiter are not "
        "statements) = 1",
    ),
    decision_row(
        "multiline_collection_literal",
        """
        def rows():
            table = [
                1,
                2,
                3,
            ]
            return table
        """,
        2,
        "1 (assignment, however the literal is wrapped) + 1 (return) = 2",
    ),
    decision_row(
        "decorator_on_the_measured_function",
        """
        @register
        def add(left, right):
            return left + right
        """,
        1,
        "1 (return); the decorator is not in the body at all = 1",
    ),
    decision_row(
        "comments_and_blank_lines",
        """
        def add(left, right):
            # kept as two steps on purpose

            total = left + right

            # nothing here is a statement
            return total
        """,
        2,
        "1 (assignment) + 1 (return); comments and blanks are not "
        "statements = 2",
    ),
    decision_row(
        "signature_wrapped_across_lines",
        """
        def add(
            left,
            right,
        ):
            return left + right
        """,
        1,
        "1 (return); the signature is not part of the body = 1",
    ),
    # --- Simple statements that are easy to miscount ------------------
    decision_row(
        "global_declaration",
        """
        def bump():
            global counter
            counter = counter + 1
        """,
        2,
        "1 (global) + 1 (assignment) = 2",
    ),
    decision_row(
        "nonlocal_declaration",
        """
        def inner():
            nonlocal total
            total = 1
        """,
        2,
        "1 (nonlocal) + 1 (assignment) = 2",
    ),
    decision_row(
        "assert_with_message",
        """
        def check(value):
            assert value > 0, 'must be positive'
            return value
        """,
        2,
        "1 (assert; its message is an operand, not prose) + 1 (return) = 2",
    ),
    decision_row(
        "del_of_a_subscript",
        """
        def drop(mapping, key):
            del mapping[key]
            return mapping
        """,
        2,
        "1 (del) + 1 (return) = 2",
    ),
    decision_row(
        "raise_from_cause",
        """
        def rethrow(error):
            raise ValueError('bad') from error
        """,
        1,
        "1 (one raise; the cause is an operand) = 1",
    ),
    decision_row(
        "bare_raise_in_a_handler",
        """
        def retry(path):
            try:
                open(path)
            except OSError:
                raise
        """,
        3,
        "1 (try) + 1 (open) + 1 (bare raise) = 3",
    ),
    decision_row(
        "plain_import",
        """
        def load():
            import json
            return json
        """,
        2,
        "1 (import) + 1 (return) = 2",
    ),
    decision_row(
        "from_import",
        """
        def load():
            from json import loads
            return loads
        """,
        2,
        "1 (from-import, however many names) + 1 (return) = 2",
    ),
    decision_row(
        "augmented_assignment",
        """
        def bump(total):
            total += 1
            return total
        """,
        2,
        "1 (augmented assignment) + 1 (return) = 2",
    ),
    decision_row(
        "annotated_assignment_with_value",
        """
        def make():
            total: int = 0
            return total
        """,
        2,
        "1 (annotated assignment) + 1 (return) = 2",
    ),
    decision_row(
        "annotated_assignment_without_value",
        """
        def declare():
            total: int
            return 0
        """,
        2,
        "1 (a bare annotation is still a statement; only prose and "
        "nested definitions are qualified) + 1 (return) = 2",
    ),
    decision_row(
        "walrus_in_a_condition",
        """
        def parse(raw):
            if (parsed := int(raw)) > 0:
                return parsed
            return 0
        """,
        3,
        "1 (if; the walrus is inside its test, an expression) + 1 "
        "(body) + 1 (trailing return) = 3",
    ),
    decision_row(
        "chained_assignment",
        """
        def reset():
            first = second = 0
            return first + second
        """,
        2,
        "1 (one assignment with two targets) + 1 (return) = 2",
    ),
    decision_row(
        "starred_assignment",
        """
        def split(items):
            head, *rest = items
            return head, rest
        """,
        2,
        "1 (one assignment) + 1 (return) = 2",
    ),
    decision_row(
        "async_for",
        """
        async def collect(items):
            async for item in items:
                print(item)
        """,
        2,
        "1 (async for, counted like its synchronous peer) + 1 (print) = 2",
    ),
    decision_row(
        "async_with",
        """
        async def collect(path):
            async with open(path) as handle:
                return await handle.read()
        """,
        2,
        "1 (async with) + 1 (return; the await is an operand) = 2",
    ),
    decision_row(
        "await_as_a_statement",
        """
        async def wait(delay):
            await sleep(delay)
        """,
        1,
        "1 (one expression statement) = 1",
    ),
    decision_row(
        "yield_in_a_loop",
        """
        def emit(items):
            for item in items:
                yield item
        """,
        2,
        "1 (for) + 1 (the yield expression statement) = 2",
    ),
    decision_row(
        "yield_from",
        """
        def emit(items):
            yield from items
        """,
        1,
        "1 (one expression statement) = 1",
    ),
    decision_row(
        "type_alias_statement",
        """
        def declare():
            type Row = list[int]
            return Row
        """,
        2,
        "1 (the type statement) + 1 (return) = 2",
    ),
    decision_row(
        "two_statements_split_by_semicolon",
        """
        def reset():
            first = 0; second = 1
            return first + second
        """,
        3,
        "1 + 1 (two statements, one line -- the unit is the statement) "
        "+ 1 (return) = 3",
    ),
    decision_row(
        "async_def_at_top_level",
        """
        async def add(left, right):
            return left + right
        """,
        1,
        "1 (return); an async def is measured like a def = 1",
    ),
    # --- Compositions where the sum and the nesting differ ------------
    decision_row(
        "flat_chain_of_seven_statements",
        """
        def describe(code):
            if code == 200:
                return 'ok'
            if code == 404:
                return 'missing'
            if code == 500:
                return 'error'
            return '?'
        """,
        7,
        "3 (ifs) + 3 (their bodies) + 1 (trailing return) = 7, though "
        "nothing encloses anything",
    ),
    decision_row(
        "nested_chain_of_seven_statements",
        """
        def describe(code, ready, verbose):
            if code:
                if ready:
                    if verbose:
                        return 'all'
                    return 'plain'
                return 'idle'
            return '?'
        """,
        7,
        "3 (ifs) + 4 (returns) = 7; the same sum as the flat chain, "
        "because the sum ignores nesting",
    ),
    decision_row(
        "except_body_holds_a_loop_holding_an_if",
        """
        def retry(paths):
            try:
                return open(paths[0]).read()
            except OSError:
                for path in paths:
                    if path:
                        return open(path).read()
            return ''
        """,
        6,
        "1 (try) + 1 (try body) + 1 (for) + 1 (if) + 1 (its return) + 1 "
        "(trailing return) = 6",
    ),
    decision_row(
        "prose_and_a_wrapped_call",
        """
        def report(name, total, limit):
            'Raise when the total is over the limit.'
            if total <= limit:
                return
            raise ValueError(
                f'{name} reported {total}, '
                f'which is over the limit of {limit}'
            )
        """,
        3,
        "0 (docstring) + 1 (if) + 1 (bare return) + 1 (raise) = 3",
    ),
    decision_row(
        "loop_with_a_match_inside",
        """
        def route(commands):
            for command in commands:
                match command:
                    case 'send':
                        print(command)
                    case _:
                        continue
            return None
        """,
        5,
        "1 (for) + 1 (match) + 1 (print) + 1 (continue) + 1 (return) = 5",
    ),
    decision_row(
        "deep_mixed_composition",
        """
        def summarize(rows, limit):
            'Return how many rows were seen.'
            total = 0
            for row in rows:
                with open(row) as handle:
                    while handle:
                        total += 1
                        if total > limit:
                            break
            return total
        """,
        8,
        "0 (docstring) + 1 (assignment) + 1 (for) + 1 (with) + 1 "
        "(while) + 1 (+=) + 1 (if) + 1 (break) + 1 (return) = 8",
    ),
)

ROW_IDENTIFIERS: list[str] = [row.key for row in DECISION_TABLE]


def definition_of(source: str) -> ast.FunctionDef | ast.AsyncFunctionDef:
    """Return the single definition a row's source defines.

    Example:
        >>> type(definition_of("def add(left):\\n    return left\\n"))
        <class 'ast.FunctionDef'>
    """
    definition = ast.parse(source).body[0]
    if not isinstance(definition, ast.FunctionDef | ast.AsyncFunctionDef):
        raise TypeError(f"row source defines no function:\n{source}")
    return definition


def disagreement_message(row: DecisionRow, counted: int) -> str:
    """Return the message a row prints when the count is not the derived
    one.

    Example:
        >>> row = decision_row(
        ...     "empty", "def f():\\n    pass\\n", 1, "1")
        >>> disagreement_message(row, 2).splitlines()[0]
        'empty: counted 2, but the rule gives 1 as 1'
    """
    return (
        f"{row.key}: counted {counted}, but the rule gives "
        f"{row.expected} as {row.derivation}\n{row.source}"
    )


@pytest.mark.parametrize("row", DECISION_TABLE, ids=ROW_IDENTIFIERS)
def test_implementation_reports_the_hand_derived_count(
    row: DecisionRow,
) -> None:
    definition = definition_of(row.source)
    counted = count_function_statements(definition)
    assert counted == row.expected, disagreement_message(row, counted)


@pytest.mark.parametrize("row", DECISION_TABLE, ids=ROW_IDENTIFIERS)
def test_reference_model_reports_the_hand_derived_count(
    row: DecisionRow,
) -> None:
    definition = definition_of(row.source)
    counted = count_of_function(definition)
    assert counted == row.expected, disagreement_message(row, counted)


def test_reference_model_reports_zero_for_a_class() -> None:
    # A class body is not asked Q-read (cognitive_load.md, "A class body
    # has no step count"), so 0 is the rule, not a missing case. The
    # derivation: no clause counts a class body; each method is a
    # function body measured on its own.
    definition = ast.parse(
        dedent(
            """
            class Holder:
                limit = 3

                def read(self):
                    return self.limit
            """
        )
    ).body[0]
    assert count_of_function(definition) == 0
