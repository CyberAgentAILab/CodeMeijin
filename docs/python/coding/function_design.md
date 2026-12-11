# Function Design Guidelines

This document covers best practices for designing clean, maintainable functions in Python.

## Use Early Returns to Reduce Nesting

**Rule & rationale:** [Use Early Returns to Reduce Nesting](../../principles/function_design.md#use-early-returns-to-reduce-nesting).

Python-specific example (`if/elif/else` chain vs. aggressive early returns):

**Avoid this:**

```python
def get_value():
    v = None # Or some default value
    if condition_a():
        v = 'a'
    elif condition_b():
        v = 'b'
    else:
        v = 'c'
    return v

condition_a = lambda: False
condition_b = lambda: True
assert get_value() == 'b'
```

**Prefer this (aggressive early returns):**

```python
def get_value():
    if condition_a():
        return 'a'
    if condition_b():
        return 'b'
    return 'c'

condition_a = lambda: False
condition_b = lambda: True
assert get_value() == 'b'
```

**Advanced example:**

```python
def route_authenticated_request(request):
    # Guard clauses with early returns
    if request is None:
        return "Error: No request provided"
    if not request.is_valid():
        return "Error: Invalid request"
    if not request.has_permission():
        return "Error: Permission denied"
    if request.is_cached():
        return request.get_cached_result()

    # Main logic only executes if all conditions pass
    return request.process()

class FakeRequest:
    def is_valid(self):
        return True
    def has_permission(self):
        return True
    def is_cached(self):
        return False
    def process(self):
        return "processed"

assert route_authenticated_request(None) == "Error: No request provided"
assert route_authenticated_request(FakeRequest()) == "processed"
```

## Avoid Reassigning Variables (with exceptions for transformation pipelines)

**Core rule & rationale:** [Avoid Reassigning Variables to Different Purposes](../../principles/function_design.md#avoid-reassigning-variables-to-different-purposes).

The core rule is: don't reassign a variable to a semantically different purpose. However, reassignment is acceptable when transforming data through a pipeline where the variable always represents the **same semantic concept**. This Python section elaborates on that transformation-pipeline exception.

### ❌ Avoid: Reassignment for Different Purposes

When variables are reused for completely different purposes, it creates confusion:

**Bad example:**
```python
def build_suffixed_number_string(number):
    # Variables serve DIFFERENT purposes at different points
    number_value = number                    # number_value is a number
    number_text = str(number_value)          # number_text is a string
    number_value = number_text + 'a'         # NOW number_value is a string (different purpose!)
    number_text = number_text + number_value # number_text changes meaning again
    return number_text

assert build_suffixed_number_string(5) == "55a"
```

**Problem:** Variables change their semantic meaning. `number_value` starts as a number, becomes a string. Readers must track these changing purposes.

**Good example - use descriptive names:**
```python
def build_suffixed_number_string(number):
    # Each variable has a single, clear purpose
    number_as_string = str(number)
    string_with_suffix = number_as_string + 'a'
    combined_string = number_as_string + string_with_suffix
    return combined_string

assert build_suffixed_number_string(5) == "55a"
```

### ✅ Acceptable: Reassignment in Transformation Pipelines

When a variable represents the **same concept** being progressively transformed, reassignment is acceptable and often clearer than creating many intermediate names:

**Good example - transformation pipeline:**
<!-- not executed: illustrative pipeline over undefined stage helpers -->
<!-- pytest.mark.skip -->
```python
def detect_persons_in_frame(detector_model, frame_image, config):
    detections = run_inference(detector_model, frame_image)
    detections = squeeze_batch_dimension(detections)
    detections = reorder_score_if_needed(detections, config["score_last"])
    detections = add_batch_id_column(detections)
    return detections
```

**Why this is acceptable:**

- `detections` always means "detection results" - the semantic purpose never changes
- Each transformation is a clear, single-step operation
- The pipeline pattern is immediately recognizable
- Common in data processing (pandas, numpy, functional programming)

**Also good - explicit intermediate names:**
<!-- not executed: illustrative pipeline over undefined stage helpers -->
<!-- pytest.mark.skip -->
```python
def detect_persons_in_frame(detector_model, frame_image, config):
    # Alternative: use descriptive intermediate names
    raw_detections = run_inference(detector_model, frame_image)
    detections_2d = squeeze_batch_dimension(raw_detections)
    detections_reordered = reorder_score_if_needed(detections_2d, config["score_last"])
    detections_with_batch = add_batch_id_column(detections_reordered)
    return detections_with_batch
```

**Both approaches are valid.** Choose based on context:

- Use **reassignment** when the transformation pipeline is obvious and the concept stays the same
- Use **intermediate names** when each stage has distinct significance or you need to reference earlier stages

### Key Principle: Semantic Consistency

✅ **Acceptable reassignment:** Variable always represents the same thing
<!-- not executed: illustrative pipeline over undefined stage helpers -->
<!-- pytest.mark.skip -->
```python
data = load_data()
data = clean_data(data)
data = normalize_data(data)
# 'data' is always "the dataset", just in different states
```

❌ **Avoid reassignment:** Variable represents different things
```python
calculate_sum = sum
format_as_string = str
numbers = [1, 2, 3]

result = calculate_sum(numbers)
result = format_as_string(result)  # type: ignore[assignment]  # Now it's a string, not a number
result = len(result)  # type: ignore[arg-type]  # Now it's a length, not formatted data
# 'result' means something completely different at each step

assert result == 1
```

### Guidelines for Transformation Pipelines

When using reassignment in transformation pipelines:

1. **Use helper functions** - Extract transformation logic into named functions
2. **Keep transformations simple** - Each step should be a single, clear operation
3. **Document non-obvious aspects of the pipeline** - Explain rationale, invariants, or ordering constraints; avoid redundant "Step 1/2/3" comments when helper names already communicate the stages
4. **Maintain semantic consistency** - Variable should always represent the same concept

**Example following all guidelines:**
<!-- not executed: illustrative pipeline over undefined stage helpers -->
<!-- pytest.mark.skip -->
```python
def filter_confident_detections(raw_output, config):
    detections = extract_detections(raw_output)
    detections = filter_by_confidence(detections)
    detections = scale_coordinates(detections)
    return detections
```

## Use Descriptive, Unabbreviated Names

**Core rule & rationale:** [Use Descriptive, Unabbreviated Names](../../principles/function_design.md#use-descriptive-unabbreviated-names).

**Absolutely forbidden abbreviations (Python):**

* `df` → Use `dataframe`, `raw_metrics_dataframe`, `scores_dataframe`
* `ax` → Use `plot_axis`, `chart_axis`, `subplot_axis`
* `cv` → Use `coefficient_of_variation`
* `i`, `j`, `k` → Use `index`, `row_index`, `column_index`
* `img` → Use `image`, `user_profile_image`, `processed_image`
* `calc_val()` → Use `calculate_final_value()`
* `iterdir()` → Use `iterate_directory()`
* `e` → Use `exception`, `error`
* `f` → Use `file_handle`, `output_file`

**Required naming patterns (Python):**

- Variables: `descriptive_noun` (e.g., `user_profile_image`, `calculation_result`)
- Functions: `verb_descriptive_noun` (e.g., `calculate_final_value`, `parse_configuration_file`)
- Booleans: `is_descriptive` or `has_descriptive` (e.g., `is_valid_configuration`, `has_required_fields`)

**Exception — single-expression scope** (see [principle](../../principles/function_design.md#exception-single-expression-scope)): short or single-letter names are allowed when the variable's binding and every use fit inside one expression — a comprehension, generator expression, or lambda. Within that one expression the name's form is not judged; even an abbreviation from the "absolutely forbidden" list above is acceptable there. That list applies only to statement-level bindings (regular variables, `def`-function parameters, `for`-loop targets) — not to a lambda parameter, which lives inside the expression.

```python
values = [1, 2, 3, 4]
words = ["ok", "fine", "hi"]

squares = [v * v for v in values]               # OK: bound and used within one expression
total = sum(n * n for n in values)              # OK: generator expression
longest = max(words, key=lambda w: len(w))      # OK: a lambda is a single expression

running_total = 0
for value in values:                            # NOT `for v in values:` — statement-level loop
    running_total += value

assert squares == [1, 4, 9, 16]
assert total == 30
assert longest == "fine"
assert running_total == 10
```

## Follow the Single Responsibility Principle

**Rule & rationale:** [Single Responsibility Principle](../../principles/function_design.md#single-responsibility-principle).

Python-specific example:

**Avoid this (function doing multiple things):**

```python
def process_data_and_save(data):
    """This function does too many things at once."""
    # Calculate average
    total = sum(data)
    average = total / len(data)

    # Format result
    result = f"Average: {average:.2f}"

    # Save to file
    with open('result.txt', 'w') as f:
        f.write(result)

    return average


import contextlib
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as work_dir:
    with contextlib.chdir(work_dir):
        assert process_data_and_save([2, 4, 6]) == 4.0
        assert Path('result.txt').read_text() == "Average: 4.00"
```

**Prefer this (separate functions with single responsibilities):**

```python
def calculate_average(data):
    """Calculate the average of a list of numbers."""
    return sum(data) / len(data)

def format_result(average):
    """Format the average as a string."""
    return f"Average: {average:.2f}"

def save_to_file(content, filename):
    """Save content to a file."""
    with open(filename, 'w') as f:
        f.write(content)

def save_formatted_report(data):
    """Save the formatted average report to result.txt."""
    average = calculate_average(data)
    formatted_result = format_result(average)
    save_to_file(formatted_result, 'result.txt')
    return average

assert calculate_average([2, 4, 6]) == 4.0
assert format_result(4.0) == "Average: 4.00"

import tempfile
import os
with tempfile.TemporaryDirectory() as report_dir:
    report_path = os.path.join(report_dir, 'result.txt')
    save_to_file('Average: 4.00', report_path)
    with open(report_path) as report_file:
        assert report_file.read() == 'Average: 4.00'
```

## Keep Functions and Classes Small

**Rule, size limits, counting methodology & rationale:** [Keep Functions and Classes Small](../../principles/function_design.md#keep-functions-and-classes-small).

The function-size limit of [SMELL-C1](../../smells/SMELL-C1.md) applies here; the examples below show how the statement count works in Python.

### What Counts as One Statement

In Python a step is a statement, and only statements **inside the function body** count. [What Counts as One Step](../../principles/function_design.md#what-counts-as-one-step) is the definition: it settles prose, nested definitions, and the constructs that are not steps at all. The examples below apply it to Python.

**Statements that COUNT:**
```python
def filter_and_transform_active(items):  # signature line — not a statement
    result = []                          # 1
    for item in items:                   # 2
        if item.is_valid():              # 3
            processed = transform(item)  # 4
            result.append(processed)     # 5
    return result                        # 6

from types import SimpleNamespace
def transform(item):
    return item.value * 2
items = [
    SimpleNamespace(value=1, is_valid=lambda: True),
    SimpleNamespace(value=2, is_valid=lambda: False),
    SimpleNamespace(value=3, is_valid=lambda: True),
]
assert filter_and_transform_active(items) == [2, 6]
```
*6 statements counted*

**Statements that DON'T count:**
```python
def filter_and_transform_active(items):
    """
    Process and transform valid items.

    Args:
        items: List of items to process
    Returns:
        List of processed items
    """
    # Filter valid items first
    result = []

    # Process each valid item
    for item in items:
        if item.is_valid():
            # Transform and collect
            processed = transform(item)
            result.append(processed)

    return result

from types import SimpleNamespace
def transform(item):
    return item.value * 2
items = [
    SimpleNamespace(value=1, is_valid=lambda: True),
    SimpleNamespace(value=2, is_valid=lambda: False),
    SimpleNamespace(value=3, is_valid=lambda: True),
]
assert filter_and_transform_active(items) == [2, 6]
```
*Still 6 statements counted*

**Wrapping is free too:**
```python
def record_rejection(logger, order_identifier, reason, retry_after_seconds):
    logger.append(                                       # 1 — one call, one statement
        {
            'order': order_identifier,
            'reason': reason,
            'retry_after': retry_after_seconds,
        }
    )
    return len(logger)                                   # 2

entries: list[dict[str, object]] = []
assert record_rejection(entries, 'A-1', 'out of stock', 30) == 1
assert entries[0]['retry_after'] == 30
```
*2 statements counted* — a single call split across seven physical lines still costs one.
This is the difference from a physical-line count, which would charge this body 8 and so
charge the author for the formatter's choice.

**How to count:**

- **`check-quality`** reports the statement count and threshold for SMELL-C1
  findings. See the [tool manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md)
  for usage and rule levels.
- **Manual counting**: count the statements the reader walks; prose is free and a nested
  definition costs one

**Key Principle:** Well-documented code with extensive comments and docstrings is encouraged and doesn't count against the limit.

For the full function-size scale and the encouragement of single-line functions, see the principle doc linked above.

**Examples of excellent single-line functions (Python):**

```python
def calculate_tax(amount):
    return amount * 0.08

def get_valid_files(file_list):
    return [f for f in file_list if f.suffix == '.csv']

def format_currency(amount):
    return f"${amount:.2f}"

def is_weekend(date):
    return date.weekday() >= 5

def extract_usernames(users):
    return [user.name for user in users if user.is_active]

from pathlib import Path
from collections import namedtuple
import datetime

assert calculate_tax(100) == 8.0
assert get_valid_files([Path('a.csv'), Path('b.txt'), Path('c.csv')]) == [Path('a.csv'), Path('c.csv')]
assert format_currency(5) == "$5.00"
assert is_weekend(datetime.date(2000, 1, 1)) is True   # a Saturday
assert is_weekend(datetime.date(2000, 1, 3)) is False  # a Monday

User = namedtuple('User', ['name', 'is_active'])
assert extract_usernames([User('alice', True), User('bob', False)]) == ['alice']
```

## Function Arguments Limits

**Rule, limits & rationale:** [Function Arguments Limits](../../principles/function_design.md#function-arguments-limits).

The limit of [SMELL-H1](../../smells/SMELL-H1.md) and the guidance against artificial parameter grouping apply here. The Python-specific example below shows refactoring a too-many-arguments function into focused functions.

**Avoid this (too many arguments):**
```python
def process_csv_file(input_file, output_file, encoding, start_row, end_row, validate, transform):
    # 7 arguments - violation!
    with open(input_file, 'r', encoding=encoding) as f:
        data = f.read().split('\n')[start_row:end_row]
        if validate:
            data = [row for row in data if row.strip()]
        if transform:
            data = [row.upper() for row in data]

    with open(output_file, 'w', encoding=encoding) as f:
        f.write('\n'.join(data))

import tempfile
import os
with tempfile.TemporaryDirectory() as work_dir:
    input_path = os.path.join(work_dir, 'src.txt')
    output_path = os.path.join(work_dir, 'dst.txt')
    with open(input_path, 'w', encoding='utf-8') as source_file:
        source_file.write('a\n\nb\nc')
    process_csv_file(input_path, output_path, 'utf-8', 0, 4, True, True)
    with open(output_path, encoding='utf-8') as result_file:
        assert result_file.read() == 'A\nB\nC'
```

**AVOID this (artificial grouping - reduces flexibility):**
```python
from dataclasses import dataclass

@dataclass
class ProcessingConfig:
    encoding: str
    start_row: int
    end_row: int
    validate: bool
    transform: bool

def process_csv_file(input_file, output_file, config):
    # 3 arguments but poor design - creates system-wide dependencies!
    # Problem: If multiple parts of code use ProcessingConfig,
    # you cannot modify its structure without breaking other components
    with open(input_file, 'r', encoding=config.encoding) as f:
        data = f.read().split('\n')[config.start_row:config.end_row]
        if config.validate:
            data = [row for row in data if row.strip()]
        if config.transform:
            data = [row.upper() for row in data]

    with open(output_file, 'w', encoding=config.encoding) as f:
        f.write('\n'.join(data))

import tempfile
import os
processing_config = ProcessingConfig(encoding='utf-8', start_row=0, end_row=4, validate=True, transform=True)
with tempfile.TemporaryDirectory() as work_dir:
    input_path = os.path.join(work_dir, 'src.txt')
    output_path = os.path.join(work_dir, 'dst.txt')
    with open(input_path, 'w', encoding='utf-8') as source_file:
        source_file.write('a\n\nb\nc')
    process_csv_file(input_path, output_path, processing_config)
    with open(output_path, encoding='utf-8') as result_file:
        assert result_file.read() == 'A\nB\nC'
```

(See the principle doc above for why artificial grouping reduces flexibility.)

**Prefer this (split into focused functions):**
```python
def read_lines(filepath, encoding):
    # 2 arguments - focused on reading
    with open(filepath, 'r', encoding=encoding) as f:
        return f.read().split('\n')

def filter_nonempty_rows(rows):
    # 1 argument - focused on filtering
    return [row for row in rows if row.strip()]

def uppercase_rows(rows):
    # 1 argument - focused on transformation
    return [row.upper() for row in rows]

def write_lines(rows, filepath, encoding):
    # 3 arguments - focused on writing
    with open(filepath, 'w', encoding=encoding) as f:
        f.write('\n'.join(rows))

def copy_nonempty_rows_uppercased(src_path, dst_path, encoding, start_row, end_row):
    # 5 arguments - main orchestration function
    rows = read_lines(src_path, encoding)
    nonempty_rows = filter_nonempty_rows(rows[start_row:end_row])
    uppercased_rows = uppercase_rows(nonempty_rows)
    write_lines(uppercased_rows, dst_path, encoding)

assert filter_nonempty_rows(['a', '', 'b', '  ']) == ['a', 'b']
assert uppercase_rows(['a', 'b']) == ['A', 'B']

import tempfile
import os
with tempfile.TemporaryDirectory() as work_dir:
    source_path = os.path.join(work_dir, 'src.txt')
    destination_path = os.path.join(work_dir, 'dst.txt')
    with open(source_path, 'w', encoding='utf-8') as source_file:
        source_file.write('a\n\nb\nc')
    copy_nonempty_rows_uppercased(source_path, destination_path, 'utf-8', 0, 4)
    with open(destination_path, encoding='utf-8') as destination_file:
        assert destination_file.read() == 'A\nB\nC'
```

## Function Arguments Must Accept Specific Types

**Core rule & rationale:** [Accept Specific Types (No Type-Based Dispatch)](../../principles/function_design.md#accept-specific-types-no-type-based-dispatch).

**Python detection:** the violation shows up as `isinstance()` checks that branch on the input type to give different behavior or results per type. Any such function MUST be refactored so it only accepts one specific type; type conversion belongs in the caller.

**Exception:** a parser at an [input boundary](../../principles/input_boundaries.md). It annotates its parameter as `object`, not `Any`, and every path returns one single output type or raises. `isinstance()` in such a parser is allowed.

**Exception:** inspecting a [variant of a named family](../../principles/function_design.md#exception-inspecting-a-variant-of-a-named-family). The parameter is annotated with one name for the family: a base class such as `ast.stmt`, or a type alias such as `type Shape = Circle | Square`. `X | None` counts as that one name. `isinstance()` and `match` class patterns on such a parameter are allowed when every path returns one type, again allowing `| None`. A union written out in the annotation (`def area(shape: Circle | Square)`) is a violation, and so is `Any` or a missing annotation.

**Avoid this (multiple type handling):**
<!-- not executed: requires pandas -->
<!-- pytest.mark.skip -->
```python
def process_data(data):
    """Bad: Handles multiple input types internally."""
    if isinstance(data, list):
        dataframe = pd.DataFrame(data)
    elif isinstance(data, dict):
        dataframe = pd.DataFrame([data])
    else:
        dataframe = data  # Assume it's already a DataFrame

    return dataframe.sum()
```

**Prefer this (specific type expectation):**
```python
def sum_dataframe_columns(dataframe):
    """Good: Clear expectation of DataFrame input."""
    return dataframe.sum()

# Callers handle conversion:
# For list: sum_dataframe_columns(pd.DataFrame(my_list))
# For dict: sum_dataframe_columns(pd.DataFrame([my_dict]))
# For DataFrame: sum_dataframe_columns(my_dataframe)

from types import SimpleNamespace
fake_dataframe = SimpleNamespace(sum=lambda: 42)
assert sum_dataframe_columns(fake_dataframe) == 42
```

## Return New Values Instead of Modifying Arguments

**Rule & rationale:** [Return New Values Instead of Modifying Arguments](../../principles/function_design.md#return-new-values-instead-of-modifying-arguments).

**Python detection:** Python has no *runtime-enforced* const/ref distinction like C++ (`T&` vs `const T&`) — `process(data)` looks identical whether or not it mutates `data`. You can *hint* read-only intent with abstract types (`Sequence`, `Mapping`) in annotations, but nothing enforces it, so the safe default is to return a new value instead.

**Avoid this (silent in-place mutation):**
```python
def append_summary(records, summary):
    records.append(summary)  # Caller has no idea this mutates the argument

def normalize_scores(scores):
    for index in range(len(scores)):
        scores[index] /= 100.0   # Invisible side-effect on caller's list

records_list = [1, 2]
append_summary(records_list, 3)
assert records_list == [1, 2, 3]

scores_list = [50.0, 100.0]
normalize_scores(scores_list)
assert scores_list == [0.5, 1.0]
```

**Prefer this (explicit return):**
```python
def append_summary(records, summary):
    return records + [summary]

def normalize_scores(scores):
    return [score / 100.0 for score in scores]

assert append_summary([1, 2], 3) == [1, 2, 3]
assert normalize_scores([50.0, 100.0]) == [0.5, 1.0]
```

## Function Composition and Orchestration

**Rule, orchestrator-vs-utility model & rationale:** [Function Composition and Orchestration](../../principles/function_design.md#function-composition-and-orchestration).

The Python examples below illustrate flat orchestration, API-style modules, and the orchestration-vs-utility distinction.

### Avoid Deep Call Chains

**Avoid this (deep call chain - hard to trace):**
```python
def process_user_data(users):
    return format_results(users)  # What happens? Must open file

def format_results(users):
    return transform_users(users)  # What happens? Must open file

def transform_users(users):
    return filter_active_users(users)  # What happens? Must open file

def filter_active_users(users):
    return [u for u in users if u.is_active]  # Finally, actual logic!

from types import SimpleNamespace
sample_users = [SimpleNamespace(is_active=True), SimpleNamespace(is_active=False)]
assert process_user_data(sample_users) == [sample_users[0]]
```

**Prefer this (flat orchestration - clear flow):**
<!-- not executed: imports a module that does not exist here -->
<!-- pytest.mark.skip -->
```python
from user_filtering import filter_active_users
from user_transformation import apply_user_transforms
from output_formatting import format_as_json

def build_permission_map(users):
    # Explicit orchestration - clear data flow
    active_users = filter_active_users(users)
    transformed_users = apply_user_transforms(active_users)
    formatted_results = format_as_json(transformed_users)
    return formatted_results
```

### API-Style Module Design

Think of your modules like `numpy` or Python's `pathlib` — each function independently useful.

**Good API-style module (like numpy):**
```python
# string_formatting.py - Each function is independently useful
def capitalize_words(text):
    return ' '.join(word.capitalize() for word in text.split())

def remove_extra_whitespace(text):
    return ' '.join(text.split())

def truncate_with_ellipsis(text, max_length):
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + '...'

assert capitalize_words('hello world') == 'Hello World'
assert remove_extra_whitespace('a   b  c') == 'a b c'
assert truncate_with_ellipsis('hello world', 8) == 'hello...'
assert truncate_with_ellipsis('hi', 8) == 'hi'
```

Each function performs actual work. You can call any of them directly.

**Bad chain-heavy module:**
```python
# string_formatting.py - Functions just call each other
def format_text(text):
    return finalize_text(text)  # Just delegates

def finalize_text(text):
    return apply_formatting(text)  # Just delegates

def apply_formatting(text):
    return text.upper()  # Finally does something

assert format_text('hi') == 'HI'
```

### Orchestration vs. Utility Functions

**Good balance:**
<!-- not executed: imports a module that does not exist here -->
<!-- pytest.mark.skip -->
```python
# utilities.py - API-style utilities
def calculate_average(numbers):
    return sum(numbers) / len(numbers)

def filter_positive(numbers):
    return [n for n in numbers if n > 0]

def round_to_decimals(number, decimals):
    return round(number, decimals)

# orchestration.py - Compose utilities
from utilities import calculate_average, filter_positive, round_to_decimals

def analyze_data(numbers):
    # Orchestration with explicit data flow
    positive_numbers = filter_positive(numbers)
    average_value = calculate_average(positive_numbers)
    rounded_result = round_to_decimals(average_value, 2)
    return rounded_result
```

**Bad: All orchestration, no utilities:**
```python
def analyze_data(numbers):
    return round_result(numbers)

def round_result(numbers):
    return calculate_and_round(numbers)

def calculate_and_round(numbers):
    return round(sum([n for n in numbers if n > 0]) / len(numbers), 2)

assert analyze_data([1, 2, 3, -1]) == 1.5
```
