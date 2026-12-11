# Executable Specifications in Python

[Specification SSoT](../../principles/specification_ssot.md) states which form
a specification takes for a given kind of property: a decision table for a
finite set of condition combinations, a type where only certain states are
legal, a property where a law holds over a whole domain, a reference model
where correctness is obvious only in a naive version. It names an instrument
for several of those forms — `csv`, the doctest runner, Hypothesis, CrossHair
— as evidence that an approved format has a battle-tested parser behind it,
and it states the limits a technique carries in any language: a counterexample
search refutes and never proves, and a bounded model check checks a model that
someone has to keep mapped to the code by hand.

This page names the Python instrument for each of those rungs, and states what
stops each one working — including limits that are the instrument's own rather
than the technique's, such as what makes CrossHair stop exploring a particular
Python function.

**It names tools, not their surface.** No flag names, no exit codes, no
decorator signatures: those change with a release, and a guideline that pins
them goes stale without anyone noticing. For how to invoke a tool, read that
tool's own documentation, which stays current.

## The ladder and its Python instruments

| What you can say about the unit | Form | Python instrument |
|---|---|---|
| The outcome for a finite set of condition combinations | decision table | `csv` from the standard library, read by a parametrized test |
| Only certain states are legal | type | annotations plus a frozen `dataclass`, `NamedTuple`, `Enum` or `Literal`, checked by a type checker |
| Point examples tied to one function | doctest | `doctest` from the standard library, collected by the test runner |
| A law holds for all inputs in a domain | property | a property framework (Hypothesis) |
| The same law, stated at the function boundary where a search can read it | contract | a counterexample search (CrossHair) |
| The correct output is unknown, but how it must change is known | metamorphic relation | the same property framework |
| Correctness is obvious in a slow naive version | reference model | plain Python, compared by a differential test |
| Behavior must not change across a revision | differential over revisions | a counterexample search, comparing two revisions of one function |

The examples below all specify one small unit — grouping caller→callee edges
into an adjacency map — so that each rung is a different thing said about the
same code rather than a new domain to learn.

## Finite condition combinations: a table the test reads

The specification is the table, and it lives in its own file so a reviewer reads
a grid instead of code. `csv` parses it; nothing hand-rolled sits in the trust
chain. The example inlines the text so the block runs, but in a repository the
argument is a file's contents.

```python
import csv
import io

SEVERITY_TABLE = """rule_id,severity
C1,critical
H2,high
M7,medium
"""


def severity_of(rule_id: str, table_text: str) -> str:
    """Return the severity the table assigns to a rule ID."""
    for table_row in csv.DictReader(io.StringIO(table_text)):
        if table_row["rule_id"] == rule_id:
            return table_row["severity"]
    raise KeyError(rule_id)


assert severity_of("C1", SEVERITY_TABLE) == "critical"
assert severity_of("M7", SEVERITY_TABLE) == "medium"
```

## Only legal states: put the constraint in the type

The cheapest rung, because it is checked before any test runs. A violation
always carries the line it was found on; a clean-file result has nowhere to put
one, so the illegal combination cannot be constructed.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Violation:
    rule_id: str
    line_number: int


@dataclass(frozen=True)
class CleanFile:
    path: str


assert Violation("C1", 42).line_number == 42
assert not hasattr(CleanFile("call_graph.py"), "line_number")
```

## Point examples: doctest, where the docstring is the test

A doctest cannot state a law — it pins points — but it never drifts from the
code, because the example a reader sees is the one that executed. In a
repository the test runner collects these; the block below runs the example
itself, so that this page's own example is executed too.

```python
import doctest


def adjacency_of(edges: list[tuple[str, str]]) -> dict[str, list[str]]:
    """Group caller→callee edges into an adjacency map.

    Example:
        >>> adjacency_of([("main", "read"), ("main", "write")])
        {'main': ['read', 'write']}
    """
    adjacency: dict[str, list[str]] = {}
    for caller, callee in edges:
        adjacency.setdefault(caller, []).append(callee)
    return adjacency


assert adjacency_of.__doc__ is not None
docstring_test = doctest.DocTestParser().get_doctest(
    adjacency_of.__doc__, {"adjacency_of": adjacency_of},
    "adjacency_of", None, 0,
)
runner = doctest.DocTestRunner(verbose=False)
runner.run(docstring_test)
assert runner.tries == 1, "the docstring example did not run"
assert runner.failures == 0
```

## A law over the whole domain: a property framework

The law here is that every edge given ends up under its own caller. It holds for
any list of edges, which is what a point example cannot say.

`derandomize=True` is what
[Specification SSoT](../../principles/specification_ssot.md) asks for wherever
intermittent failure is unacceptable: inputs are derived from the test rather
than from a moving seed, so the same commit always sees the same inputs.

<!-- pytest-codeblocks:cont -->
```python
from hypothesis import given, settings, strategies

FUNCTION_NAMES = strategies.text(min_size=1, max_size=3)


@given(strategies.lists(strategies.tuples(FUNCTION_NAMES, FUNCTION_NAMES)))
@settings(derandomize=True, max_examples=25, deadline=None)
def every_edge_appears_under_its_caller(edges) -> None:
    adjacency = adjacency_of(edges)
    for caller, callee in edges:
        assert callee in adjacency[caller]


every_edge_appears_under_its_caller()
```

## Correctness obvious only in a naive version: a reference model

Write the slow, obviously-correct version, and let a differential test compare
the fast one against it. The model is the specification; where the two disagree,
the model is right.

<!-- pytest-codeblocks:cont -->
```python
def adjacency_of_naively(
    edges: list[tuple[str, str]],
) -> dict[str, list[str]]:
    """The same map, built the obviously-correct way: one caller at a time."""
    callers = [caller for caller, _ in edges]
    return {
        caller: [callee for source, callee in edges if source == caller]
        for caller in callers
    }


@given(strategies.lists(strategies.tuples(FUNCTION_NAMES, FUNCTION_NAMES)))
@settings(derandomize=True, max_examples=25, deadline=None)
def fast_agrees_with_the_model(edges) -> None:
    assert adjacency_of(edges) == adjacency_of_naively(edges)


fast_agrees_with_the_model()
```

## A law stated at the function boundary: a contract

A contract states the law at the function boundary: what the caller must supply,
and what the result must satisfy. Written this way it is checked on every call
during the test suite — and it is also the form a **counterexample search** can
read, which is the next section.

Any carrier a search recognizes will do, and this guideline prescribes none:
a postcondition written in the docstring, decorators from a design-by-contract
library, or plain `assert` statements — leading ones stating what the input must
satisfy, later ones stating what the result must. The example uses the last,
because it needs no dependency.

<!-- pytest-codeblocks:cont -->
```python
def adjacency_of_under_contract(
    edges: list[tuple[str, str]],
) -> dict[str, list[str]]:
    """Group edges into an adjacency map, stating the law it obeys."""
    assert all(callee for _, callee in edges), "no callee may be empty"
    adjacency = adjacency_of(edges)
    edges_recorded = sum(len(callees) for callees in adjacency.values())
    assert edges_recorded == len(edges), "every edge must be recorded once"
    return adjacency


assert adjacency_of_under_contract([("main", "read")]) == {"main": ["read"]}
```

## Searching for a counterexample instead of sampling one

A property framework generates inputs and hopes one of them breaks the law. A
counterexample search instead explores the function's execution paths with a
solver, and reports a concrete input that violates the contract. CrossHair is
the Python instrument; it reads the contract carriers named above, and analyzes
only functions that carry at least one condition, since a function that asserts
nothing has nothing to refute.

Four things about it decide where it is worth using:

- **It refutes; it does not prove.** A clean result means no counterexample was
  found within the search's budget. Bound that budget by work done rather than
  by elapsed time, so the result does not depend on how fast the machine was.
- **It reads the implementation, not a model of it**, so no mapping between a
  model and the code has to be maintained. This is what distinguishes it from a
  bounded model check.
- **It needs the types to be precise**, the behavior to be deterministic, and
  the arguments to be copyable and comparable. Vague annotations shrink what it
  can explore.
- **It degrades on native code.** A symbolic value is made concrete as soon as
  it reaches an implementation written in C. A unit that takes Python source
  text hits that at the parser, so the search collapses into ordinary testing
  at the first parse and buys nothing there. Specify such a unit with a
  reference model compared over generated source instead — the rung above.

## Verifying that a change preserves behavior

The search has a second use that needs no contract at all: give it the same
function from two revisions, and it looks for an input on which they disagree.
That answers a question no amount of reading a diff settles — whether a change
presented as a refactoring is one — and it answers it with a concrete input
rather than an opinion. Check out the base revision alongside the working tree
(a `git worktree` is enough) and compare the two copies of the function.

The same caveat governs the result: finding no difference is not a proof of
equivalence, only the absence of a counterexample within the budget.
