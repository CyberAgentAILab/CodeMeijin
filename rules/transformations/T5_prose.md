**Problem:** Mutation breaks referential transparency: the same method call returns different results depending on which methods ran before it, so call order becomes a hidden input. Methods develop hidden call-order dependencies. Testing any method in isolation becomes impossible. State tracking requires reading all methods that might have modified a variable.

**Solution:** Return data from methods instead of storing it. Pass data as explicit arguments between functions. Set members once at construction and never reassign them. If the class has no shared constants, dissolve it into standalone functions.

**Guideline:** [Python Code Structure](../python/coding/code_structure.md#when-to-use-classes)

## Python

```python
# BEFORE: raw_records and filtered_records are mutable shared state
# Methods must be called in a specific order or they raise errors
class DataPipelineBefore:
    def __init__(self):
        self.raw_records = None
        self.filtered_records = None

    def load_records(self, source):
        self.raw_records = [line.strip() for line in source.split('\n')]

    def filter_records(self):
        self.filtered_records = [r for r in self.raw_records if r]

    def get_summary(self):
        return {
            'count': len(self.filtered_records),
            'first': self.filtered_records[0] if self.filtered_records else None
        }


pipeline = DataPipelineBefore()
pipeline.load_records("  first \n\n  second  \n")
pipeline.filter_records()
assert pipeline.get_summary() == {'count': 2, 'first': 'first'}
```

```python
# AFTER: no shared state; each function is independently callable and testable
def load_records_from_source(source):
    return [line.strip() for line in source.split('\n')]


def filter_empty_records(records):
    return [record for record in records if record]


def build_record_summary(records):
    return {'count': len(records), 'first': records[0] if records else None}


def load_filter_and_summarize(source):
    raw_records = load_records_from_source(source)
    valid_records = filter_empty_records(raw_records)
    summary = build_record_summary(valid_records)
    return summary


assert load_filter_and_summarize("  first \n\n  second  \n") == {'count': 2, 'first': 'first'}
```

## TypeScript

```typescript
interface RecordSummary {
    count: number;
    first: string | null;
}

// BEFORE: methods share mutable state; calling order is an implicit contract
class DataPipelineBefore {
    private rawRecords: string[] | null = null;
    private filteredRecords: string[] | null = null;

    loadRecords(source: string): void {
        this.rawRecords = source.split('\n').map(line => line.trim());
    }

    filterRecords(): void {
        if (this.rawRecords === null) throw new Error('Must call loadRecords first');
        this.filteredRecords = this.rawRecords.filter(record => record.length > 0);
    }

    getSummary(): RecordSummary {
        if (this.filteredRecords === null) throw new Error('Must call filterRecords first');
        return { count: this.filteredRecords.length, first: this.filteredRecords[0] ?? null };
    }
}
```

```typescript
interface RecordSummary {
    count: number;
    first: string | null;
}

// AFTER: standalone functions with explicit data flow; each is independently testable
function loadRecordsFromSource(source: string): string[] {
    return source.split('\n').map(line => line.trim());
}

function filterEmptyRecords(records: string[]): string[] {
    return records.filter(record => record.length > 0);
}

function buildRecordSummary(records: string[]): RecordSummary {
    return { count: records.length, first: records[0] ?? null };
}

function loadFilterAndSummarize(source: string): RecordSummary {
    const rawRecords = loadRecordsFromSource(source);
    const validRecords = filterEmptyRecords(rawRecords);
    const summary = buildRecordSummary(validRecords);
    return summary;
}
```

## Sub-pattern: build-then-freeze (per-run cache)

**When:** a class exists only to *memoize* results in a mutable member dict that
is populated lazily as methods run — a hand-rolled cache. The standard fix for
memoization is `functools.cache` / `functools.lru_cache` on a function, and you
should reach for that first. But `functools.cache` is **process-global**: it
outlives any single run and cannot be scoped to one analysis pass, one request,
or one instance. When the cache must live and die with a single run — e.g. tests
reparse the same paths with different content across cases — `functools.cache`
is structurally unsuitable, and a lazily-mutated member cache looks like the only
option.

It is not. **Build-then-freeze** keeps the mutation but confines it to *local*
variables inside a builder function, then exports the result as a readonly value.
Local mutation is fully SMELL-C3 compliant (it is construction, not
after-construction member state), and every caller receives an immutable cache
whose contents cannot change under it.

**Rule of thumb:** accumulate in locals, return frozen. Never memoize into a
member dict that survives the method that wrote it.

```python
# BEFORE: lazily-populated mutable member cache (SMELL-C3 deviation).
# The member dict is written on every cache miss — after construction.
def parse_file_functions(file_path):
    return (f"{file_path}::func",)  # stand-in for an expensive parse


class ParsedFileCache:
    def __init__(self):
        self._functions_by_file = {}  # mutated on every cache miss, after construction

    def load_functions(self, file_path):
        if file_path not in self._functions_by_file:
            self._functions_by_file[file_path] = parse_file_functions(file_path)
        return self._functions_by_file[file_path]


lazy_cache = ParsedFileCache()
assert lazy_cache._functions_by_file == {}
assert lazy_cache.load_functions("a.py") == ("a.py::func",)
# The member changed after construction: this is the SMELL-C3 deviation.
assert lazy_cache._functions_by_file == {"a.py": ("a.py::func",)}
```

```python
# AFTER: a builder accumulates in a LOCAL dict, then freezes it — outer mapping
# and leaf values alike — into a readonly value. Nothing it hands back can be
# mutated by a caller, and no member is assigned or mutated after construction.
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType


def parse_file_functions(file_path):
    return (f"{file_path}::func",)  # stand-in for an expensive parse


@dataclass(frozen=True)
class ParseCache:
    functions_by_file: Mapping[str, tuple[str, ...]]

    def load_functions(self, file_path):
        return self.functions_by_file.get(file_path, ())


def build_parse_cache(entry_files):
    functions_by_file = {}  # local: mutation here is construction, not shared state
    for file_path in entry_files:
        functions_by_file[file_path] = parse_file_functions(file_path)
    return ParseCache(MappingProxyType(functions_by_file))


cache = build_parse_cache(["a.py", "b.py"])
assert cache.load_functions("a.py") == ("a.py::func",)
assert cache.load_functions("missing.py") == ()  # unknown path → empty, not a raise
```

Because the cache is built once with all data upfront and is readonly thereafter,
it collapses into the same shape as any other constructed-then-frozen record —
and one cache can be built over the union of a run's inputs and shared across
them, instead of rebuilt per input.

`frozen=True` only stops the *fields* from being rebound; the collections they
hold are still mutable. Freeze what you hand back too — both the outer mapping
and its leaf values — as read-only views (`types.MappingProxyType` for dicts,
tuples for lists), so the immutability guarantee actually holds.
