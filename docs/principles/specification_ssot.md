# Specification as a Single Source of Truth

A test is only meaningful if its expected value comes from somewhere other than
the code it is checking. A test whose expected value is copied from — or
computed by running — the implementation under test does not verify anything; it
freezes the current behavior, bugs included. This is a **tautological test**.
Avoiding it is not about choosing a language; it is about giving every
assertion an **oracle** — a source of truth for the expected
value — that is a *fixed point independent of the implementation*.

This document is the single source of truth for **how to represent that fixed
point**: in what form to write a specification so that it is (1) independent of
the implementation, (2) executable with as little manual translation as
possible, and (3) able to state general rules, not just individual examples.

> For where oracles fit in the wider testing workflow, see
> [Testing Principles](./testing.md#where-expected-values-come-from-test-oracles).

---

## Decision Procedure (start here)

Given a unit you need to specify, classify the *kind of property* it has, then
read off the technique and the format. Do not search for one universal form —
match the form to the property.

```
What is the strongest thing you can say about the unit?

1. "For a finite set of condition combinations, here is the outcome."
   → DECISION TABLE, stored in a battle-tested format, read directly by a
     parametrized test.                                             → Example 1

2. "Only certain states are legal."
   → Encode the constraint in the TYPE / SCHEMA. Make illegal states
     unrepresentable. (Cheapest; enforced at compile/parse time.)   → Example 2

3. "A law holds for ALL inputs in a domain."
   (round-trip, idempotence, invariant, ordering, algebraic identity)
   → PROPERTY / CONTRACT (the intensional core) + 2–3 anchors.       → Example 3

4. "I cannot compute the correct output, but I know how the output must
    CHANGE when the input changes."
   → METAMORPHIC test (relations between inputs).                    → Example 4

5. "There is no single correct output; only a relation the result must satisfy."
   (non-deterministic / relational specs)
   → POSTCONDITION PREDICATE only. Never assert a specific value.    → Example 5

6. "Correctness is obvious for a slow, naive version but not the real one."
   → REFERENCE MODEL + differential test.                           → Example 6

7. "An invariant must hold across all interleavings / all reachable states."
   → INVARIANT expressed in code; escalate to a formal model (TLA+/Alloy)
     when all interleavings must be covered, not just sampled.       → Example 7
```

The three-axis model behind this procedure is in
[The Concepts](#the-concepts-behind-the-procedure) below. Read it once; the
procedure is the day-to-day tool.

---

## Format Selection: human-readable AND battle-tested parser

When a specification lives in its own file (decision tables, schemas), the file
reaches the test through a *parser*. That parser is code in the trust chain. If
it is hand-rolled, it is untested code that can **silently corrupt the spec**.
The worst case: the parser skips one row of the spec file. That row's test case
never runs, the suite still passes, and nothing reports the missing case.

**Rule: an SSoT file format must be both (a) readable by a human reviewer and
(b) parsable by a battle-tested, widely-used parser.** A format that forces you
to hand-roll a parser (e.g. splitting a Markdown table on `|`) is not an
approved SSoT format, however pretty it renders.

| Spec shape | Approved format | Battle-tested parser | Why it wins |
|------------|-----------------|----------------------|-------------|
| Flat decision table (rows × columns) | **CSV / TSV** | `csv` (stdlib) | Reads as a grid for review; stdlib parser; fails loud on malformed input |
| Nested / typed / optional fields | **JSON + JSON Schema** | `json` (stdlib) + a schema validator | Structure is validated; a malformed spec is rejected *before* tests run |
| Point examples tied to one function | **doctest** | the doctest runner (stdlib) | The doc string *is* the executed test — zero drift |
| Universal law over a domain | **property test** | a property framework (e.g. Hypothesis) | One line quantifies the whole valid domain |
| Universal law, searched instead of sampled | **contract on the function** | a counterexample search (e.g. CrossHair for Python) | A solver walks the function's execution paths for a violating input, instead of drawing random ones |
| Function-boundary constraints | **types / schema** | the compiler / validator | Illegal states cannot be constructed at all |
| Stateful protocol | **reference model in code** | the language runtime | Differential comparison; no bespoke file parser at all |

Two rules apply **regardless of format**:

- **Test the loader.** A spec loader is a utility function; give it a small
  known fixture and verify it yields the expected rows. Prefer formats that
  minimize the loader's bespoke logic so there is less to trust.
- **Fail loud, never shrink silently.** Validate each loaded row (known enum
  values, no empty required fields) and reject the run on anything unexpected,
  so a garbled parse cannot quietly reduce coverage.

---

## The Concepts Behind the Procedure

A specification is good along three *independent* axes. The goal is the corner
where all three are high.

### Axis 1 — Independence (avoids tautology)

The oracle must not be derived from the implementation under test.

```
Bad dependency:  implementation ──→ expected value   (bug is frozen in)
Good dependency: specification  ──→ expected value
                 specification  ──→ implementation
                 (test and implementation are siblings; the spec is their parent)
```

For AI-assisted work this is sharper: if one context writes both the
implementation and its test, the two share the same misunderstanding and "agree
to be wrong." Freeze the spec first; generate implementation and test from it
*separately*, without showing the test author the implementation.

### Axis 2 — Executability (avoids drift)

The real variable is **the amount of manual translation between a sentence a
human reads and a pass/fail result**. Less translation = more executable. The
same rule at each level shows where drift hides:

- **Level 0 — prose.** "You cannot withdraw more than the balance." Translation
  is entirely in a human's head; the document silently goes stale.
- **Level 1 — Gherkin (Given/When/Then style).** Readable, but what `Then the withdrawal is rejected`
  actually asserts lives in separate glue code. Two artifacts → drift hides in
  the glue.
- **Level 2 — a table the test reads.** The grid a human reviews *is* the grid
  the test iterates. Edit the table, the test changes.
- **Level 3 — property / contract.** The sentence *is* the assertion.
- **Level 4 — type / schema.** The illegal state cannot be built; no check even
  runs.

### Axis 3 — Intensionality (raises the expressiveness ceiling)

- **Extensional**: define by enumerating input→output points (doctest, example
  tables, snapshots).
- **Intensional**: define by a rule that holds for all inputs — `∀x. P(x)`
  (properties, contracts, invariants, types).

Infinitely many functions pass a finite set of examples — including wrong ones.
**Examples can refute and illustrate a spec, but cannot define it.** Making the
examples executable does not close that gap: a doctest is still only a list of
points. A specification claims something about *every* input in its domain. When
that domain is large, only an intensional rule (`∀x. P(x)`) can state the claim;
a passing example is only a *witness* — it confirms one input and says nothing
about the rest.

This argument assumes an **unbounded (or large) input domain** — that is where
finite examples leave gaps. When the domain is *small and finite* (a 3-value enum
`{none, pre, stable}`, a handful of condition combinations), enumerating every
input **is** the complete spec: the decision table of Example 1 is exhaustive, not
"a few examples," and a property that just re-samples those same values adds
nothing. Intensionality raises the *ceiling*; it is only worth reaching for when
the domain is large enough that points cannot cover it.

Some specs cannot even be written extensionally without distortion: for a
non-deterministic operation ("return some unused valid id"), asserting a
specific returned value over-specifies the implementation's internal state — the
faithful form is a postcondition predicate (Example 5).

### The two failure modes, and why you need both kinds

- Extensional-only → **too weak**: passes wrong implementations.
- Intensional-only → **vacuity**: `assert isinstance(result, int)` quantifies the
  whole domain but checks nothing; a plausibly-wrong law (`balance + amount`
  instead of `balance - amount`) passes review. Only a concrete point catches
  that.

> **A mature spec = an intensional core (the `∀` law) + a few extensional
> anchors (points that pin the intent and break vacuity).** The examples return
> not as the protagonist but as witnesses.

**When no universal law exists, stay extensional — do not manufacture one.** Some
units genuinely have no round-trip, invariant, ordering, or metamorphic relation:
a formatting/glue function like `requirement_cell(...) -> "P0 (required)"` maps a
requirement to a display string and nothing more. Forcing a property onto it
yields exactly the vacuity above — `assert isinstance(cell, str)` — which is
worse than the honest by-example spec it replaces. For such a unit the correct
SSoT is a small decision table (Example 1) or a few reviewed anchors, not a
property. Reach for intensionality only when a real law is available to state.

### Where each technique sits

| Technique | (a) States `∀`? | (b) Covers the space? | Independent? |
|-----------|-----------------|-----------------------|--------------|
| doctest / example table | ✗ points only | ✗ points only | ✓ (if approved) |
| property-based | ✓ | △ random sample | ✓ |
| contract + counterexample search | ✓ | △ execution paths within a budget | ✓ |
| metamorphic | ✓ (a relation) | △ sample | ✓✓ never touches a correct value |
| reference model / differential | ✓ | △ sample | ✓✓ separate implementation |
| type / schema | ✓ | ✓ whole domain | ✓ |
| bounded model check (TLA+/Alloy) | ✓ | ✓ bounded space | ✓ |

Coverage (b) is a dial you turn *after* the spec is intensional: sample →
bounded exhaustive → proof, according to risk.

The *contract + counterexample search* and *bounded model check* rows differ
in *what they read*, and that difference outweighs their coverage on most
units. A bounded model check covers a state space exhaustively — the strongest
guarantee in the table — but what it checks is a model, a separate artifact
from the implementation. Nothing carries the result across to the code until
someone writes the mapping between the two by hand and keeps it in step as the
code changes; when that mapping drifts, a verified model says nothing about
what ships. A counterexample search reads the implementation itself and pays
for that in coverage: it explores execution paths under a budget, so a clean
result means no counterexample was found within that budget — it refutes, and
never proves. Choose by which of the two gaps you can afford to maintain, and
bound the search by work done rather than by elapsed time, so a result does
not depend on how fast the machine was.

Whether an instrument for a rung exists at all depends on the language, so check
what yours offers before committing to a rung. A rung with no instrument in your
language is a fact about tooling, and the answer is the strongest rung that does
have one — not a weaker spec than the unit deserves.

---

## Running Property Tests in Practice

The techniques above assume a property framework that *generates* inputs. That
generation has two operational consequences worth planning for.

### Keep CI deterministic

A property test explores fresh inputs each run, so a rare counterexample can
surface on a run where **no code changed** — turning CI red intermittently and
eroding trust in the suite. Make failures reproducible:

- Save each counterexample the framework discovers, and commit the saved
  examples, so a failing input re-runs until it is fixed, rather than
  vanishing on the next run.
- Where flakiness is unacceptable, make input generation deterministic:
  derive the inputs from the test rather than from a moving seed, so the same
  commit always sees the same inputs.
- Treat a fresh counterexample as a **real finding**: reproduce it from the
  saved example, add it as an anchor, then fix the code.

### Place the property at the behavioral seam, not on every extracted unit

Property generation costs setup and runtime, and the function-size design rules
multiply units by extraction — so a property per micro-utility is both expensive
and often artificial. Put the property where the *behavior* lives:

- **Test the seam, cover helpers implicitly.** When the size rule splits a
  function into helpers, state the property on the function callers actually
  invoke — its observable behavior — not on each helper. That property exercises
  the helpers through real call paths; a property invented for a helper asserts
  an internal contract no caller depends on.
- **Reserve properties for algorithmic / transformation units** (a codec, a
  sort, a search, a state machine) where a universal law genuinely holds. Pure
  formatting or glue has no such law (see the vacuity note above) and should stay
  a decision table or a few anchors. In practice only a minority of a module's
  units warrant a property; that is expected, not under-testing.

---

## Pitfalls

- **Golden master / snapshot without human approval.** Fixing "whatever the
  implementation prints today" as the expected value is tautology in disguise. A
  snapshot is an oracle *only* when a human approved the initial values as
  specification.
- **Gherkin glue decays into implementation calls.** If the `Then` step calls
  the implementation's own internal function, independence is gone.
- **Bespoke parser for a spec file.** See
  [Format Selection](#format-selection-human-readable-and-battle-tested-parser):
  prefer a battle-tested parser; test the loader; fail loud.
- **Vacuous properties.** A `∀` that asserts nothing (type-only checks) or a
  law that is subtly wrong. Break it with anchor examples.

---

## Worked Examples

Each example shows the three artifacts — **specification**, **source**, and
**test**. The running domain is *withdrawing from an account balance*; other
domains are defined in one line where they first appear.

<a id="example-1--business-rules--a-decision-table-the-test-reads"></a>

### Example 1: Business rules: a decision table the test reads

Finite, discrete condition combinations. The table itself is the SSoT, stored as
CSV (grid-readable, stdlib parser, fails loud).

**Spec — `spec/withdrawal.csv`**

```csv
balance,amount,expected_balance,outcome
10000,3000,7000,ok
10000,10000,0,ok
10000,10001,-,rejected
```

**Source**

```python
class InsufficientFunds(Exception):
    pass

def withdraw(balance, amount):
    if amount > balance:
        raise InsufficientFunds
    return balance - amount
```

**Test** — reads the table row by row; the expected values come from the table,
not the code. A validator makes a garbled parse fail loud rather than shrink
coverage silently.

<!-- pytest-codeblocks:cont -->
```python
import csv
import io

# In practice: Path("spec/withdrawal.csv").read_text(); inlined so the block runs.
spec_csv = """balance,amount,expected_balance,outcome
10000,3000,7000,ok
10000,10000,0,ok
10000,10001,-,rejected
"""

def spec_rows(csv_text):
    return list(csv.DictReader(io.StringIO(csv_text)))

for row in spec_rows(spec_csv):
    if row["outcome"] == "rejected":
        try:
            withdraw(int(row["balance"]), int(row["amount"]))
            raise AssertionError("spec says this must be rejected")
        except InsufficientFunds:
            pass
    else:
        assert withdraw(int(row["balance"]), int(row["amount"])) == int(row["expected_balance"])
```

A decision table is extensional; if a general law also exists, add a property
(Example 3) so the whole domain is covered, not only the listed rows.

### Example 2: Legal states only: make illegal states unrepresentable

An **order** here has three states: in a cart, paid, shipped. A shipped order
must carry a tracking number; a cart must not. Encode the rule in the type so the
illegal state cannot be built.

In a language with structural sum types, this is a **compile-time** guarantee —
the check never runs because the illegal value cannot exist. *(The TypeScript
block below is a compile-time illustration; the Python CI does not execute it.)*

```typescript
type Order =
  | { readonly kind: "cart";    readonly items: readonly string[] }
  | { readonly kind: "paid";    readonly items: readonly string[]; readonly paidAt: string }
  | { readonly kind: "shipped"; readonly items: readonly string[]; readonly paidAt: string; readonly trackingNumber: string };

// @ts-expect-error a shipped order without a tracking number cannot be constructed
const invalid: Order = { kind: "shipped", items: [], paidAt: "2026-01-01" };
```

Python states the same rule in two layers. Before the code runs, a static type
checker rejects the illegal construction, as the TypeScript compiler does
above. At **construction time**, `tracking_number` has no default value, so
building a shipped order without one raises `TypeError` rather than producing
an illegal order. `frozen=True` stops a valid order from being changed into an
illegal one later.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Cart:
    items: tuple[str, ...]

@dataclass(frozen=True)
class Paid:
    items: tuple[str, ...]
    paid_at: str

@dataclass(frozen=True)
class Shipped:
    items: tuple[str, ...]
    paid_at: str
    tracking_number: str          # required only in this state

Order = Cart | Paid | Shipped
```

<!-- pytest-codeblocks:cont -->
```python
import pytest

# The illegal state — a shipped order with no tracking number — cannot be built.
# The type checker rejects the call below; the ignore marks that rejection.
with pytest.raises(TypeError):
    Shipped(items=(), paid_at="2026-01-01")  # type: ignore[call-arg]

# The only constructible shipped order carries the field its state requires.
shipped = Shipped(items=("book",), paid_at="2026-01-01", tracking_number="TRK-1")
assert shipped.tracking_number == "TRK-1"

# A cart legitimately has no tracking number: the field does not exist on it.
assert not hasattr(Cart(items=("book",)), "tracking_number")
```

### Example 3 — Data transformation → law (intensional core) + anchors

A **CSV-line codec** turns a list of integers into a comma-separated line and
parses it back. Its spec is a round-trip law that holds for all inputs.

**Source**

```python
def encode_row(values):
    return ",".join(str(value) for value in values)

def decode_row(line):
    if not line:
        return []
    return [int(part) for part in line.split(",")]
```

**Spec = test** — one intensional law over the whole domain, plus one extensional
anchor. The property runs on many generated inputs; the anchor pins the intent.

<!-- pytest-codeblocks:cont -->
```python
from hypothesis import given, strategies as st

@given(values=st.lists(st.integers()))
def test_decode_reverses_encode(values):   # round-trip: holds for all lists
    assert decode_row(encode_row(values)) == values

test_decode_reverses_encode()

def test_specific_row_encoding():          # anchor: pins intent, breaks vacuity
    assert encode_row([10000, 3000]) == "10000,3000"

test_specific_row_encoding()
```

Round-trip alone is satisfied by a codec that is buggy in a compensating way; the
anchor closes that hole.

### Example 4 — Correct value uncomputable → metamorphic relations

**Full-text search** `search(documents, terms)` returns the indices of documents
containing all the given terms. Writing the correct result set by hand is
impractical, so assert how the output must change when the input changes — never
touching a "correct" value.

**Source**

```python
def search(documents, terms):
    return [index for index, document in enumerate(documents) if all(term in document for term in terms)]
```

**Spec = test**

<!-- pytest-codeblocks:cont -->
```python
from hypothesis import given, strategies as st

document_strategy = st.text()
term_strategy = st.text(min_size=1)

@given(documents=st.lists(document_strategy), terms=st.lists(term_strategy, min_size=1), extra_term=term_strategy)
def test_adding_term_narrows_to_subset(documents, terms, extra_term):
    broad_hits = set(search(documents, terms))
    narrow_hits = set(search(documents, terms + [extra_term]))
    assert narrow_hits <= broad_hits

test_adding_term_narrows_to_subset()

@given(documents=st.lists(document_strategy), terms=st.lists(term_strategy, min_size=2))
def test_result_is_independent_of_term_order(documents, terms):
    assert set(search(documents, terms)) == set(search(documents, list(reversed(terms))))

test_result_is_independent_of_term_order()
```

### Example 5 — Non-deterministic spec → postcondition predicate only

`allocate(used_ids, valid_range)` returns *some* unused id within the valid
range; which one is unspecified. Asserting a specific value would over-specify
internal state. State only the relation the result must satisfy.

**Source**

```python
def allocate(used_ids, valid_range):
    for candidate in valid_range:
        if candidate not in used_ids:
            return candidate
    raise ValueError("no free id in range")
```

**Spec = test** — checks the postcondition, never a specific returned value.

<!-- pytest-codeblocks:cont -->
```python
from hypothesis import given, assume, strategies as st

@given(range_size=st.integers(1, 100), used_count=st.integers(0, 100))
def test_allocated_id_is_unused_and_within_range(range_size, used_count):
    valid_range = range(range_size)
    used_ids = frozenset(list(valid_range)[:used_count])
    assume(len(used_ids) < range_size)      # a free id must exist
    new_id = allocate(used_ids, valid_range)
    assert new_id in valid_range
    assert new_id not in used_ids

test_allocated_id_is_unused_and_within_range()
```

### Example 6 — Stateful part → reference model + differential test

An **LRU cache** has a capacity and, when full, evicts the least-recently-used
entry. Write a slow, obviously-correct reference model as the spec, run the same
operation sequence through both, and compare the observable results.

**Reference model (the spec)** — a plain list, obviously correct.

```python
def naive_get(entries, key):
    for index, (existing_key, value) in enumerate(entries):
        if existing_key == key:
            entries.append(entries.pop(index))   # mark most-recently-used
            return value
    return None

def naive_put(entries, capacity, key, value):
    for index, (existing_key, _ignored) in enumerate(entries):
        if existing_key == key:
            entries.pop(index)
            break
    entries.append((key, value))
    if len(entries) > capacity:
        entries.pop(0)                           # evict least-recently-used

def run_reference(capacity, operations):
    entries, results = [], []
    for operation in operations:
        if operation[0] == "get":
            results.append(naive_get(entries, operation[1]))
        else:
            naive_put(entries, capacity, operation[1], operation[2])
            results.append(None)
    return results
```

**Implementation under test** — the fast `OrderedDict` version.

<!-- pytest-codeblocks:cont -->
```python
from collections import OrderedDict

def fast_get(cache, key):
    if key not in cache:
        return None
    cache.move_to_end(key)
    return cache[key]

def fast_put(cache, capacity, key, value):
    cache[key] = value
    cache.move_to_end(key)
    if len(cache) > capacity:
        cache.popitem(last=False)

def run_fast(capacity, operations):
    cache, results = OrderedDict(), []
    for operation in operations:
        if operation[0] == "get":
            results.append(fast_get(cache, operation[1]))
        else:
            fast_put(cache, capacity, operation[1], operation[2])
            results.append(None)
    return results
```

**Spec = test** — a random operation sequence must produce identical results.

<!-- pytest-codeblocks:cont -->
```python
from hypothesis import given, strategies as st

key_strategy = st.integers(0, 4)
operation_strategy = st.one_of(
    st.tuples(st.just("get"), key_strategy),
    st.tuples(st.just("put"), key_strategy, st.integers()),
)

@given(operations=st.lists(operation_strategy, max_size=40))
def test_fast_cache_matches_reference_model(operations):
    assert run_fast(3, operations) == run_reference(3, operations)

test_fast_cache_matches_reference_model()
```

### Example 7 — Concurrency invariant → invariant in code (escalate to formal)

A **transfer** moves money from one account to another. Interleavings are too
many to enumerate; the core is an invariant that must survive any order: total
money is conserved.

**Source**

```python
def apply_transfer(accounts, source, destination, amount):
    accounts[source] -= amount
    accounts[destination] += amount
```

**Spec = test** — the invariant holds after every step of any sequence.

<!-- pytest-codeblocks:cont -->
```python
from hypothesis import given, strategies as st

account_strategy = st.sampled_from(["A", "B", "C"])
transfer_strategy = st.tuples(account_strategy, account_strategy, st.integers(0, 100))

@given(transfers=st.lists(transfer_strategy, max_size=30))
def test_total_balance_is_conserved(transfers):
    accounts = {"A": 1000, "B": 1000, "C": 1000}
    opening_total = sum(accounts.values())
    for source, destination, amount in transfers:
        apply_transfer(accounts, source, destination, amount)
        assert sum(accounts.values()) == opening_total

test_total_balance_is_conserved()
```

Property tests sample interleavings; when *all* interleavings must be covered,
escalate this invariant to a formal model (TLA+/Alloy).

---

## Summary

| Property kind | Technique | SSoT lives in |
|---------------|-----------|---------------|
| Legal-state constraint | type / schema | the type definition |
| Finite condition combinations | decision table | CSV/TSV read by the test |
| Universal law | property + anchors | the property |
| Uncomputable correct value | metamorphic | relations between inputs |
| Non-deterministic result | postcondition predicate | the assertion |
| Stateful part | reference model | the naive implementation |
| Concurrency invariant | invariant / formal model | the invariant |

The single design move across all rows: **maximize what the type/schema can say,
express finite rules as tables the test reads, state general rules as
properties with a few anchor examples — and always draw the expected value from
a source independent of the code under test.**
