# Code Structure Guidelines

This document covers best practices for structuring code, managing complexity, and designing classes effectively.

## Constant Configuration vs. Artificial Grouping

For the critical distinction between constant configuration and artificial grouping, and the flexibility principle behind it, see [Constant Configuration vs. Artificial Grouping](../../principles/code_structure.md#constant-configuration-vs-artificial-grouping).

Python examples of constant configuration: `self.delimiter`, `self.encoding`, `self.api_endpoint`, set once in `__init__` and never modified.

## When to Use Classes

For the class usage criteria, decision framework, and why member-variable communication is an anti-pattern, see [When to Use Classes](../../principles/code_structure.md#when-to-use-classes). Python examples follow.

**Avoid this (member variable communication):**
```python
class BadProcessor:
    def __init__(self):
        self.temp_data = None  # Bad: temporary storage
        self.result = None     # Bad: communication between methods

    def load_data(self, filename):
        # Bad: storing in member variable for other methods
        self.temp_data = open(filename).read()

    def process_data(self):
        # Bad: depends on member variable set by another method
        if self.temp_data is None:
            raise ValueError("Must call load_data first!")
        self.result = self.temp_data.upper()

    def get_result(self):
        # Bad: another hidden dependency
        return self.result


import os
import tempfile

with tempfile.TemporaryDirectory() as temp_dir:
    input_path = os.path.join(temp_dir, "input.txt")
    with open(input_path, "w") as handle:
        handle.write("hello world")

    processor = BadProcessor()
    processor.load_data(input_path)
    processor.process_data()
    assert processor.get_result() == "HELLO WORLD"
```

**Prefer this (explicit argument passing):**
```python
def load_data(filename):
    return open(filename).read()

def uppercase_content(raw_data):
    return raw_data.upper()

def load_and_uppercase(filename):
    raw_data = load_data(filename)
    return uppercase_content(raw_data)


import tempfile
import os

with tempfile.NamedTemporaryFile(
    "w", suffix=".txt", delete=False
) as handle:
    handle.write("hello world")
    temp_path = handle.name

assert uppercase_content("hello world") == "HELLO WORLD"
assert load_and_uppercase(temp_path) == "HELLO WORLD"
os.unlink(temp_path)
```

**Good class usage (shared constants):**
```python
class HttpClient:
    def __init__(self, base_url, timeout):
        self.base_url = base_url  # Constant configuration
        self.timeout = timeout    # Constant configuration

    def get(self, path):
        # Uses self.base_url and self.timeout constants
        return requests.get(self.base_url + path, timeout=self.timeout)

    def post(self, path, body):
        # Uses self.base_url and self.timeout constants
        return requests.post(self.base_url + path, json=body, timeout=self.timeout)


client = HttpClient("https://example.com", timeout=30)
assert client.base_url == "https://example.com"
assert client.timeout == 30
```

**Avoid this (no shared constants):**
```python
class DataUtils:  # Bad: just grouping unrelated functions
    def calculate_average(self, data):
        return sum(data) / len(data)

    def format_text(self, text):
        return text.strip().upper()


data_utils = DataUtils()
assert data_utils.calculate_average([2, 4, 6]) == 4.0
assert data_utils.format_text("  hello  ") == "HELLO"
```

**Prefer this (separate functions):**
```python
def calculate_average(data):
    return sum(data) / len(data)

def format_text(text):
    return text.strip().upper()


assert calculate_average([2, 4, 6]) == 4.0
assert format_text("  hello  ") == "HELLO"
```

## Module Boundaries

For when to draw a module boundary and the rules that keep it changeable (minimal stable interface, explicit data flow, one-directional dependencies), see [Module Boundaries](../../principles/code_structure.md#module-boundaries). Python specifics follow.

**Hiding internals — the `_` prefix.** Python has no enforced privacy; the convention is a leading underscore on names that are not part of the public interface, and `__all__` to declare what `from module import *` exports. Callers depend on the unprefixed names; the prefixed ones stay free to change.

```python
# trial_parsing.py — public interface: parse_trial_rows; the rest are internal
__all__ = ["parse_trial_rows"]


def _split_csv_line(line):
    return line.rstrip("\n").split(",")


def _parse_trial_row(fields):
    return {"accuracy": float(fields[0]), "latency_ms": float(fields[1])}


def parse_trial_rows(lines):
    return [_parse_trial_row(_split_csv_line(line)) for line in lines]


assert parse_trial_rows(["0.91,12.5\n"]) == [{"accuracy": 0.91, "latency_ms": 12.5}]
```

**Example (a CSV metrics workshop split into three modules):**

```
trial_parsing.py     — parse_trial_rows (public); _split_csv_line, _parse_trial_row (internal)
trial_statistics.py  — compute_mean, compute_standard_deviation, compute_min, compute_max
main.py              — orchestrates parsing → statistics with explicit data flow
```

Each module has a single domain responsibility, so a change to statistical calculations does not touch the CSV parser, and vice versa. The dependency runs one way — `main.py` imports the other two, and they import nothing from each other — so either can be tested or replaced on its own. `main.py` shows the full data flow at a glance because each step is a named function call with an explicit result. (Note `trial_statistics.py`, not `statistics.py`, so the module does not shadow the standard library.)

## Inline Comments

For the rule (write *why*, not *what*/*how*), the deletion test, and what belongs in a comment, see [Inline Comments](../../principles/code_structure.md#inline-comments). Python examples follow.

**Avoid this (What/How — code narration):**

```python
def process_user_data(user):
    # check if user is active
    if not user.is_active:
        return None

    # multiply score by 1.5 to calculate bonus
    bonus_score = user.score * 1.5

    # cap at 100
    if bonus_score > 100:
        bonus_score = 100

    return bonus_score


from types import SimpleNamespace

active_high_scorer = SimpleNamespace(is_active=True, score=80)
active_low_scorer = SimpleNamespace(is_active=True, score=40)
inactive_user = SimpleNamespace(is_active=False, score=80)

assert process_user_data(active_high_scorer) == 100  # capped from 120
assert process_user_data(active_low_scorer) == 60.0
assert process_user_data(inactive_user) is None
```

**Prefer this (Why — non-obvious reasoning only):**

```python
def calculate_loyalty_bonus(user):
    if not user.is_active:
        return None

    # 2025-Q1 marketing requirement: retained users receive a 50% score bonus,
    # capped at 100 per the scoring system's maximum value spec
    return min(user.score * 1.5, 100)


from types import SimpleNamespace

active_high_scorer = SimpleNamespace(is_active=True, score=80)
active_low_scorer = SimpleNamespace(is_active=True, score=40)
inactive_user = SimpleNamespace(is_active=False, score=80)

assert calculate_loyalty_bonus(active_high_scorer) == 100  # min(120, 100)
assert calculate_loyalty_bonus(active_low_scorer) == 60.0
assert calculate_loyalty_bonus(inactive_user) is None
```

If you cannot write the *why* without just restating the code, delete the comment entirely.
