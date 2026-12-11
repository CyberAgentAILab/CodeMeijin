**Problem:** Deep hierarchies couple behavior across many layers. Understanding any one class requires reading all ancestors. Changes to a base class ripple unpredictably through all descendants.

**Solution:** Collapse the hierarchy to within that inheritance limit. Extract shared behavior into standalone functions and call them explicitly (composition over inheritance).

**Guideline:** [Python Code Structure](../python/coding/code_structure.md#when-to-use-classes) | [TypeScript Code Structure](../typescript/coding/code_structure.md#when-to-use-classes)

## Python

```python
# BEFORE: 4-level chain — understanding ValidatedCsvProcessor requires reading all 4 classes
class FileReader:
    def read(self, path):
        with open(path) as file_handle:
            return file_handle.read()


class CsvReader(FileReader):
    def parse(self, content):
        return [line.split(',') for line in content.strip().splitlines()]


class FilteredCsvReader(CsvReader):
    def apply_filter(self, rows, predicate):
        return [row for row in rows if predicate(row)]


class ValidatedCsvProcessor(FilteredCsvReader):  # ← 4 levels — VIOLATION
    def validate(self, rows):
        return [row for row in rows if len(row) > 1]


import tempfile
import os

with tempfile.TemporaryDirectory() as csv_dir:
    csv_path = os.path.join(csv_dir, "rows.csv")
    with open(csv_path, "w", encoding="utf-8") as csv_file:
        csv_file.write("a,1\nb,2\nsingle\nc,3\n")
    processor = ValidatedCsvProcessor()
    file_content = processor.read(csv_path)
    parsed_rows = processor.parse(file_content)
    keep_high = lambda row: row[0] in {'a', 'c', 'single'}
    filtered_rows = processor.apply_filter(parsed_rows, keep_high)
    valid_rows = processor.validate(filtered_rows)
    assert valid_rows == [['a', '1'], ['c', '3']]
```

```python
# AFTER: standalone utility functions; one thin class if shared config is needed
def read_file(path):
    with open(path) as file_handle:
        return file_handle.read()


def parse_csv(content):
    return [line.split(',') for line in content.strip().splitlines()]


def filter_rows(rows, predicate):
    return [row for row in rows if predicate(row)]


def validate_rows(rows):
    return [row for row in rows if len(row) > 1]


def filter_csv_rows(path, predicate):
    content = read_file(path)
    rows = parse_csv(content)
    filtered_rows = filter_rows(rows, predicate)
    valid_rows = validate_rows(filtered_rows)
    return valid_rows


import tempfile
import os

with tempfile.TemporaryDirectory() as csv_dir:
    csv_path = os.path.join(csv_dir, "rows.csv")
    with open(csv_path, "w", encoding="utf-8") as csv_file:
        csv_file.write("a,1\nb,2\nsingle\nc,3\n")
    keep_high = lambda row: row[0] in {'a', 'c', 'single'}
    assert filter_csv_rows(csv_path, keep_high) == [['a', '1'], ['c', '3']]
```

## TypeScript

```typescript
// BEFORE: 4-level chain — ValidatedCsvProcessor behavior is spread across 4 files
class FileReader {
    read(path: string): string {
        return `contents of ${path}`;  // simplified for illustration
    }
}

class CsvReader extends FileReader {
    parse(content: string): string[][] {
        return content.trim().split('\n').map(line => line.split(','));
    }
}

class FilteredCsvReader extends CsvReader {
    applyFilter(rows: string[][], predicate: (row: string[]) => boolean): string[][] {
        return rows.filter(predicate);
    }
}

class ValidatedCsvProcessor extends FilteredCsvReader {  // ← 4 levels — VIOLATION
    validate(rows: string[][]): string[][] {
        return rows.filter(row => row.length > 1);
    }
}
```

```typescript
// AFTER: standalone functions; explicit data flow visible in one place
function readFile(path: string): string {
    return `contents of ${path}`;  // simplified for illustration
}

function parseCsv(content: string): string[][] {
    return content.trim().split('\n').map(line => line.split(','));
}

function filterRows(rows: string[][], predicate: (row: string[]) => boolean): string[][] {
    return rows.filter(predicate);
}

function validateRows(rows: string[][]): string[][] {
    return rows.filter(row => row.length > 1);
}

function filterCsvRows(path: string, predicate: (row: string[]) => boolean): string[][] {
    const content = readFile(path);
    const rows = parseCsv(content);
    const filteredRows = filterRows(rows, predicate);
    const validRows = validateRows(filteredRows);
    return validRows;
}
```
