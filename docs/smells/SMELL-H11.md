<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H11: Schema-Keyed Dict Return

**Severity:** HIGH — Fix before merging.

**Trigger:** A function returns a key-value mapping whose keys are a fixed code-time schema rather than runtime data.

**How to fix:** Return a record type with named fields, and keep a key-value mapping for keys that are runtime data. See [T17: Schema-Keyed Dict to Record Conversion](../transformations/T17.md).

In Python the record is a `NamedTuple` or a frozen `dataclass`. When an external API imposes a dict shape, use a `TypedDict` at that boundary and convert inward.

The automated detector fires on two signals:

1. The return annotation admits heterogeneous values: `-> dict`, `-> dict[str, object]`, or `-> dict[str, Any]`.
2. An unannotated function returns a dict literal whose keys are all string literals (2+) with syntactically mixed value types.

The decision rule: **keys are data → dict is correct; keys are schema → return a record** (`NamedTuple` or frozen `dataclass`). The strongest manual signal is literal-key access — if callers read the result as `settings["timeout"]`, the keys were schema all along. See [Data Shapes](../principles/data_shapes.md).

```python
# VIOLATION: three fields decided at code-time, erased into dict[str, object]
def endpoint_settings(host: str, port: int, timeout: int) -> dict[str, object]:
    return {"base_url": f"{host}:{port}", "timeout": timeout, "retry_count": 3}
```

```python
# FIXED: the shape lives in the signature; mypy checks every field access
from typing import NamedTuple

class EndpointSettings(NamedTuple):
    base_url: str
    timeout: int
    retry_count: int

def endpoint_settings(host: str, port: int, timeout: int) -> EndpointSettings:
    return EndpointSettings(f"{host}:{port}", timeout, 3)
```

**Not a violation:** a genuine mapping — keys decided by input at runtime, one value type, annotated precisely:

```python
def count_words(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return counts
```

**Also not a violation:** carrying *arbitrary external data* — decoding an unknown JSON document, loading an NPZ archive — where the keys are runtime data and the values are genuinely heterogeneous. There is no fixed code-time shape, so a `TypedDict` cannot express it and the `NamedTuple` fix does not apply. The compliant annotation is a **precise value union** (e.g. a `JsonValue` type alias), *not* `dict[str, object]` or `dict[str, Any]` — the union states the real value domain, and because it is neither `object` nor `Any` the detector does not fire on it:

```python
import json
from typing import Union, cast

# The value domain is bounded (a JSON value) even though the key set is not.
# Recursive and fully parameterized — no bare list/dict that would leak Any.
JsonValue = Union[
    str, int, float, bool, None, list["JsonValue"], dict[str, "JsonValue"]
]

def decode_json_object(text: str) -> dict[str, JsonValue]:
    decoded = json.loads(text)  # json.loads may return any JSON value
    if not isinstance(decoded, dict):
        raise ValueError("expected a JSON object at the top level")
    return cast(dict[str, JsonValue], decoded)
```

The dividing line is the same one throughout this smell: the *keys* here are runtime data (an arbitrary document decides them), so a dict is correct — only the annotation needs tightening from `object`/`Any` to the actual value union.

**Why it's harmful:** The signature stops being a contract — the real shape becomes a hidden protocol in the function body, so every reader opens the producer to learn it. Consumers re-validate what the producer already knew (the shape proof is discarded at `return`). Missing keys, typo'd keys, and wrong value types all remain representable, legal values, deferring failure to a distant `KeyError`. See [Data Shapes](../principles/data_shapes.md#what-schema-keyed-dicts-cost-in-code) for the full argument.

**Guideline:** [Data Shapes](../principles/data_shapes.md) — related: [SMELL-C3](SMELL-C3.md) (same principle for members), [SMELL-H6](SMELL-H6.md) Variant 2b (same principle for parameters)
