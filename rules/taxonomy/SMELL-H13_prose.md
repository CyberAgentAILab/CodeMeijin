The examples pin intent and break vacuous or plausibly-wrong laws. A formatting or glue unit (e.g. mapping a requirement to a display string) has no round-trip/invariant/ordering law, and forcing a property onto it yields the vacuous `assert isinstance(result, str)`; keep its by-example spec (a decision table or a few anchors). The rule also does not apply to a small finite domain (enumerate it) or an uncomputable correct value (use a metamorphic relation instead).

The domain size is the deciding factor: for a small finite domain (a 3-value enum, a fixed set of condition combinations) the enumeration *is* the complete spec (a [decision table](../principles/specification_ssot.md#example-1-business-rules-a-decision-table-the-test-reads)), and a property would only re-sample the same points.

```python
# VIOLATION — three points; infinitely many wrong implementations also pass
def reverse(items):
    return items[::-1]

assert reverse([1, 2, 3]) == [3, 2, 1]
assert reverse([]) == []
assert reverse([7]) == [7]
```

```python
# GOOD — an intensional law over the whole domain, plus a point as an anchor
from hypothesis import given, strategies as st

def reverse(items):
    return items[::-1]

@given(items=st.lists(st.integers()))
def test_reverse_is_involutive(items):     # law: reversing twice is identity
    assert reverse(reverse(items)) == items

test_reverse_is_involutive()

def test_reverse_specific():               # anchor: pins the actual ordering
    assert reverse([1, 2, 3]) == [3, 2, 1]

test_reverse_specific()
```

**Why it's harmful:** A finite set of examples is satisfied by infinitely many functions, including ones that are correct only on the listed points. Examples can refute and illustrate a spec but cannot *define* it, so an example-only suite leaves the general behavior unspecified and unprotected against regressions on unlisted inputs.

**Guideline:** [Specification SSoT](../principles/specification_ssot.md) — related: [SMELL-H12](SMELL-H12.md)
