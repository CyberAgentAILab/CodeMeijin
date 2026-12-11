**Problem:** The value's real shape (which keys exist, each value's type) lives only in the function body, so the signature stops being a contract. Every consumer re-validates the shape, typo'd or missing keys remain legal values, and mypy cannot check a single field access.

**Solution:** Define a `NamedTuple` (or frozen `dataclass`) whose fields are the former keys, and return it. When an external API imposes a dict shape (e.g. JSON), use a `TypedDict` at that boundary and convert to the record immediately. A genuine mapping — runtime keys, one value type — stays a dict with a precise annotation such as `dict[str, int]`.

**Guideline:** [Data Shapes](../principles/data_shapes.md)

## Python

```python
# BEFORE: three code-time fields erased into dict[str, object];
# callers must read this body to learn the keys and types
def summarize_orders_before(prices: list[float]) -> dict[str, object]:
    return {
        "item_count": len(prices),
        "total": sum(prices),
        "currency": "USD",
    }


assert summarize_orders_before([2.5, 1.5]) == {
    "item_count": 2,
    "total": 4.0,
    "currency": "USD",
}
```

```python
# AFTER: the shape is the signature; every field access is type-checked
from typing import NamedTuple


class OrderSummary(NamedTuple):
    item_count: int
    total: float
    currency: str


def summarize_orders(prices: list[float]) -> OrderSummary:
    return OrderSummary(len(prices), sum(prices), "USD")


order_summary = summarize_orders([2.5, 1.5])
assert order_summary == OrderSummary(item_count=2, total=4.0, currency="USD")
assert order_summary.total == 4.0
```

## TypeScript

```typescript
// BEFORE: Record<string, unknown> hides the shape from the compiler
function summarizeOrdersBefore(prices: number[]): Record<string, unknown> {
    return {
        itemCount: prices.length,
        total: prices.reduce((sum, price) => sum + price, 0),
        currency: 'USD',
    };
}
```

```typescript
// AFTER: an interface makes the shape the contract
interface OrderSummary {
    itemCount: number;
    total: number;
    currency: string;
}

function summarizeOrders(prices: number[]): OrderSummary {
    return {
        itemCount: prices.length,
        total: prices.reduce((sum, price) => sum + price, 0),
        currency: 'USD',
    };
}
```

## Note: pandas DataFrame row-builders (row dicts → `DataFrame`)

A very common shape is building a list of schema-keyed row dicts
(`list[dict[str, object]]`) and handing them to
`pandas.DataFrame(rows)`. SMELL-H11 flags the per-row builder — each row is a schema-keyed
dict. Converting the row to a `NamedTuple` works for **fixed-width** rows, but two edges are
easy to miss:

1. **Column names couple to field identifiers.** `pandas.DataFrame(list_of_namedtuples)` takes
   its column names from the NamedTuple's *field identifiers*. Those identifiers must then equal
   the module's column-name string constants (`PERSON_ID = "person_id"`, …). If a constant's
   value ever diverges from the matching field name, the DataFrame's columns silently change with
   no error — the coupling is invisible to both mypy and the reader. Keep the two in sync
   deliberately, or build the frame column-wise (below) so the constants stay the single source of
   truth for column names.

2. **Dynamic-width rows do not fit a NamedTuple at all.** When a row's keys are `SOME_ID` plus a
   runtime-length list of column names, there is no fixed field set, so no NamedTuple (and no
   `TypedDict`) can express it. Build the frame **column-wise** instead of from row dicts — the
   column names stay data, exactly where they belong:

<!-- not executed: imports pandas, which is not a project dependency -->
<!-- pytest.mark.skip -->
```python
import pandas as pd

PERSON_ID = "person_id"

def dataframe_from_columns(person_ids, metric_names, metric_matrix):
    metric_columns = {
        name: [row[index] for row in metric_matrix]
        for index, name in enumerate(metric_names)
    }
    return pd.DataFrame({PERSON_ID: person_ids, **metric_columns})
```

(The `pandas` block is illustrative and not executed in CI — pandas is not a project dependency.)
