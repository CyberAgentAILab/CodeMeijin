**Problem:** When an object groups unrelated fields, every consumer is coupled to the entire object. Adding a field for one consumer silently affects every other consumer's construction and type-checks. The object becomes a system-wide dependency rather than a focused data structure.

**Solution:** Remove the config object. Pass each parameter explicitly to the function that needs it. Each function then declares only the arguments it actually uses.

**Guideline:** [Python Code Structure](../python/coding/code_structure.md#constant-configuration-vs-artificial-grouping)

## Python

```python
from dataclasses import dataclass

# BEFORE: ProcessingConfig bundles unrelated fields shared across unrelated functions
@dataclass
class ProcessingConfig:
    delimiter: str
    encoding: str
    skip_rows: int
    max_rows: int

def read_file_t6_before(path: str, config: ProcessingConfig) -> str:
    return open(path, encoding=config.encoding).read()

def validate_rows_t6_before(config: ProcessingConfig) -> bool:
    return config.skip_rows < config.max_rows


import tempfile
import os

with tempfile.TemporaryDirectory() as temp_dir:
    sample_path = os.path.join(temp_dir, "sample.txt")
    with open(sample_path, "w", encoding="utf-8") as sample_file:
        sample_file.write("hello")
    read_config = ProcessingConfig(delimiter=",", encoding="utf-8", skip_rows=1, max_rows=10)
    assert read_file_t6_before(sample_path, read_config) == "hello"
assert validate_rows_t6_before(ProcessingConfig(delimiter=",", encoding="utf-8", skip_rows=1, max_rows=10)) is True
assert validate_rows_t6_before(ProcessingConfig(delimiter=",", encoding="utf-8", skip_rows=10, max_rows=1)) is False
```

```python
# AFTER: each function declares only the parameters it actually uses
def read_file(path: str, encoding: str) -> str:
    return open(path, encoding=encoding).read()

def validate_rows(skip_rows: int, max_rows: int) -> bool:
    return skip_rows < max_rows


import tempfile
import os

with tempfile.TemporaryDirectory() as temp_dir:
    sample_path = os.path.join(temp_dir, "sample.txt")
    with open(sample_path, "w", encoding="utf-8") as sample_file:
        sample_file.write("hello")
    assert read_file(sample_path, "utf-8") == "hello"
assert validate_rows(1, 10) is True
assert validate_rows(10, 1) is False
```

## TypeScript

```typescript
// BEFORE: ProcessingConfig bundles unrelated fields shared across unrelated functions
interface ProcessingConfig {
    delimiter: string;
    encoding: string;
    skipRows: number;
    maxRows: number;
}

function readFileT6Before(path: string, config: ProcessingConfig): string {
    return `read ${path} with encoding=${config.encoding}`;
}

function validateRowsT6Before(config: ProcessingConfig): boolean {
    return config.skipRows < config.maxRows;
}
```

```typescript
// AFTER: each function declares only the parameters it actually uses
function readFile(path: string, encoding: string): string {
    return `read ${path} with encoding=${encoding}`;
}

function validateRows(skipRows: number, maxRows: number): boolean {
    return skipRows < maxRows;
}
```
