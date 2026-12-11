# Data Shapes: Records vs Mappings

A `dict` and a record (`NamedTuple` or frozen `dataclass`) are not two styles
for the same job — they are two different *types*, built by two different type
constructors, describing two different shapes of data. Choosing between them is
a typing decision, and the type theory settles it: use a `dict` when its keys
are runtime data, and a record when its keys are fixed at code-time — a schema.
This applies wherever data takes shape: return values, parameters, and class
members.

## The Decision Rule

> **Keys are data → dict. Keys are schema → record.**

| Question | Mapping (`dict` is correct) | Record (use `NamedTuple`/`dataclass`) |
|----------|----------------------------|---------------------------------------|
| When is the key set decided? | At runtime; unbounded | When the code is written; finite |
| Do the values share one type? | Yes (`dict[str, int]`) | No — each field has its own type |
| How is it accessed? | Keys held in variables (`counts[word]`) | String literals (`x["timeout"]`) |
| Typical examples | Counters, indexes, caches | Settings, results, coordinates |

The strongest single signal is the access pattern: **if code reads or writes
an entry with a string literal (`settings["timeout"]`), the key set was known
when that line was written — the keys are schema, and the value should be a
record.**

```python
from typing import NamedTuple

# Keys are schema: the three fields were decided when this code was written.
class EndpointSettings(NamedTuple):
    base_url: str
    timeout: int
    retry_count: int

def endpoint_settings(host: str, port: int, timeout: int) -> EndpointSettings:
    return EndpointSettings(f"{host}:{port}", timeout, retry_count=3)

# Keys are data: which words appear is decided by the input at runtime.
def count_words(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return counts

assert endpoint_settings("db.example", 5432, 30).timeout == 30
assert count_words("a b a") == {"a": 2, "b": 1}
```

## Two Type Constructors

A record is a **product type**: a fixed set of named fields, where a value is
one choice from the first field's type *and* one from the second *and* so on.
The name comes from how its space of possible values is built — take the
Cartesian product of the field types. `EndpointSettings` above is the product
`str × int × int`; each field carries its own type, requiredness, and meaning,
fixed when the code is written.

A `dict` is a **homogeneous partial map**: a mapping from a key type to a
*single* shared value type, over a key set that is open and decided at runtime.
`count_words` returns a `dict[str, int]` — every key is a `str`, every value is
an `int`, and *which* keys exist depends entirely on the input text. There is
no per-key schema because there is no fixed set of keys.

These two constructors express opposite intents, so one cannot stand in for the
other without loss. Modelling a record as `dict[str, object]` throws away the
product structure: the annotation no longer says "a `str` base URL *and* an
`int` timeout *and* an `int` retry count" — it collapses all three field types
into one and says only "some `str` key retrieves some object." The distinct
per-field types, which were the whole point of the record, are erased.

## The Size of the State Space

The practical stakes of that erasure are best seen by counting how many values
each type admits — its **state space**. For a product type the count is the
product of the field-type sizes: `EndpointSettings` admits exactly the
well-formed triples of `(str, int, int)`, and nothing else. Every value of the
type is, by construction, a complete and correctly-typed set of settings —
"correctly-typed" being the static contract mypy enforces; Python checks arity,
not field types, at construction.

`dict[str, object]` used as a stand-in has an incomparably larger state space:
any set of string keys mapping to any objects. A dict missing `retry_count`, a
dict with an extra key, a dict with a typo (`"timout"`), a dict whose
`timeout` is a `str` — every one of these is a perfectly legal
`dict[str, object]`, and the type checker accepts them all. The overwhelming
majority of that type's inhabitants are *not* valid settings. The type is far
wider than the data it is meant to describe.

The engineering goal is to pick the type whose inhabitants are *exactly* the
legal values, so that an ill-formed value cannot be expressed at all — to make
illegal states unrepresentable. A record does this: failure moves from "an
unpredictable later `KeyError`" to "construction time," so an illegal shape
never comes into existence. A schema-keyed dict does the opposite: it admits
every malformed shape as a first-class value and defers the failure to whatever
code later reaches for a key that isn't there.

```python
from typing import NamedTuple

class EndpointSettings(NamedTuple):
    base_url: str
    timeout: int
    retry_count: int

# The record rejects an ill-formed value at construction — the illegal
# shape (missing retry_count) is not an inhabitant of the type at all.
try:
    EndpointSettings("db.example:5432", 30)  # type: ignore[call-arg]
    rejected = False
except TypeError:
    rejected = True
assert rejected
```

<!-- pytest-codeblocks:cont -->
```python
# The same mistake as a dict is a legal value. Construction succeeds; the
# typo surfaces only later, far from its cause, when a consumer reads the key.
settings = {"base_url": "db.example:5432", "timeut": 30}  # typo, no retry_count

try:
    settings["timeout"]
    failed_late = False
except KeyError:
    failed_late = True
assert failed_late
```

This is the same unbounded-state-space argument that rules out a mutable member
dict written by methods — data at rest — applied here to data in flight.

## When a Map Is the Right Choice

A `dict` is the right type precisely when the data genuinely *is* a homogeneous
map — when the two constructors' intents line up with reality:

- **Keys are genuinely data** — counters, indexes, caches, lookup tables:
  key sets decided by input, values sharing one type. Annotate them precisely
  (`dict[str, int]`), never `dict[str, object]`. A cache like this is a value,
  not shared mutable state: build it in local variables and freeze it into a
  read-only object rather than mutating a member dict on each miss.
- **Carrying external data at the boundary** — JSON just parsed or about to be
  serialized. Convert to a record as soon as the shape is known; do not pass
  the raw dict onward through the codebase. When the shape is *not* known —
  arbitrary JSON, an NPZ archive, any document whose keys are decided by the
  input — there is no record to convert to, and the dict is the right value.
  Even then, annotate it with the actual value domain (a precise union such as
  `dict[str, JsonValue]`), never `dict[str, object]` or `dict[str, Any]`: the
  keys are genuinely runtime data, but the values still have a bounded type.
  [Input Boundaries](./input_boundaries.md) states where that conversion
  happens and why it is not type dispatch.

## What Schema-Keyed Dicts Cost in Code

The state-space argument is abstract; its consequences are concrete. Using a
homogeneous map where the keys are really a schema exacts three recurring
costs.

### The signature stops being a contract

`-> dict[str, object]` tells the caller almost nothing. The real contract —
which keys exist and what type each value has — becomes a hidden protocol
inside the function body, so every reader must open the producer to learn the
shape. A record moves that contract back into the signature.

### Every consumer re-validates the shape

A function that builds a dict knows every key and type, then discards that
knowledge at the `return` boundary. Each consumer must re-check what the
producer already proved — validation scatters through the codebase instead of
happening once. Returning a record keeps the proof attached to the value: the
shape is parsed into a typed value once, never re-validated at each use.

### Key strings couple distant code invisibly

Producer and consumer must agree on exact key strings and their meanings — a
coupling of meaning across file boundaries, invisible to every static tool.
Renames, completion, and exhaustiveness checks all fail on string keys: the
schema is smuggled through bare strings rather than the type system. A record
downgrades the same dependency to an agreement on field names and types, which
mypy checks and IDEs refactor.

## The Type System Agrees

This is not merely a style preference — the type system itself has moved in
this direction. [PEP 589](https://peps.python.org/pep-0589/) introduced
`TypedDict` precisely because `Dict[K, V]` "doesn't properly support the common
pattern where the type of a dictionary value depends on the string value of the
key" — the very homogeneity described above. The ecosystem has kept adding
record-like structure to dict typing since, with
[PEP 655](https://peps.python.org/pep-0655/) (per-key requiredness) and
[PEP 705](https://peps.python.org/pep-0705/) (read-only items). Where a fixed
schema is unavoidable in dict form, a `TypedDict` recovers most of a record's
guarantees; a plain `NamedTuple` or frozen `dataclass` recovers all of them.

## The Same Principle at Three Placements

The intro named three places where data takes shape: return values, parameters,
and class members. The records-vs-mappings rule is one principle seen from three
angles — each placement has its own failure mode when a schema is modelled as a
dict, and the same fix restores the shape to a record.

| Placement | How the schema-as-dict mistake shows up | Fix |
|-----------|------------------------------------------|-----|
| Class member | A member dict that methods keep writing to — its state space is the whole call history, not a fixed set of fields | Set the fields once at construction; keep members constant |
| Parameter | A function reads only a few literal keys of a dict argument, so the argument's real shape is a hidden subset of it | Pass those fields as explicit, typed parameters |
| Return value | A function returns a schema-keyed dict, discarding at `return` the shape it just proved | Return a `NamedTuple` or frozen `dataclass` |
