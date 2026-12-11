**Problem:** Deep call chains force readers to jump through multiple files to understand what a function does. Functions A and B add no value — they are pure indirection.

**Solution:** Identify the functions that perform real work. Write an orchestrator that calls them directly, using explicit intermediate variables to show data flow.

**Guideline:** [Python Function Design](../python/coding/function_design.md#avoid-deep-call-chains)

## Python

```python
# BEFORE: run_pipeline_t4_before → clean_and_transform → normalize_data/apply_scoring → work
# Understanding what happens requires reading 3 function bodies
def run_pipeline_t4_before(raw_data):
    return clean_and_transform(raw_data)


def clean_and_transform(data):
    return apply_scoring(normalize_data(data))


def normalize_data(data):
    return [item for item in data if item is not None]


def apply_scoring(data):
    return [{'name': item['name'], 'score': item['value'] * 10} for item in data]


raw_input = [{'name': 'a', 'value': 3}, None, {'name': 'b', 'value': 5}]
assert run_pipeline_t4_before(raw_input) == [
    {'name': 'a', 'score': 30},
    {'name': 'b', 'score': 50},
]
```

```python
# AFTER: orchestrator calls utility functions directly; data flow is explicit
def remove_null_items(data):
    return [item for item in data if item is not None]


def compute_scores(data):
    return [{'name': item['name'], 'score': item['value'] * 10} for item in data]


def filter_nulls_and_score(raw_data):
    cleaned_data = remove_null_items(raw_data)
    scored_data = compute_scores(cleaned_data)
    return scored_data


raw_input = [{'name': 'a', 'value': 3}, None, {'name': 'b', 'value': 5}]
assert filter_nulls_and_score(raw_input) == [
    {'name': 'a', 'score': 30},
    {'name': 'b', 'score': 50},
]
```

## TypeScript

```typescript
interface RawItem {
    name: string;
    value: number;
}

interface ScoredItem {
    name: string;
    score: number;
}

// BEFORE: three levels of delegation before real work happens
function runPipelineT4Before(rawData: (RawItem | null)[]): ScoredItem[] {
    return cleanAndTransform(rawData);
}

function cleanAndTransform(data: (RawItem | null)[]): ScoredItem[] {
    return applyScoring(normalizeData(data));
}

function normalizeData(data: (RawItem | null)[]): RawItem[] {
    return data.filter((item): item is RawItem => item !== null);
}

function applyScoring(data: RawItem[]): ScoredItem[] {
    return data.map(item => ({ name: item.name, score: item.value * 10 }));
}
```

```typescript
interface RawItem {
    name: string;
    value: number;
}

interface ScoredItem {
    name: string;
    score: number;
}

// AFTER: utilities do real work; orchestrator shows the full data flow
function removeNullItems(data: (RawItem | null)[]): RawItem[] {
    return data.filter((item): item is RawItem => item !== null);
}

function computeScores(data: RawItem[]): ScoredItem[] {
    return data.map(item => ({ name: item.name, score: item.value * 10 }));
}

function filterNullsAndScore(rawData: (RawItem | null)[]): ScoredItem[] {
    const cleanedData = removeNullItems(rawData);
    const scoredData = computeScores(cleanedData);
    return scoredData;
}
```

### Class initializer variant

The same pattern appears when `__init__` delegates to a private method that only wraps a utility function. The private method adds a call-chain level without adding logic.

<!-- not executed: requires an undefined open_database_connection helper -->
<!-- pytest.mark.skip -->
```python
# BEFORE: __init__ → _connect → open_database_connection (3 levels before real work)
class ReportGenerator:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self._connect()

    def _connect(self):
        self.connection = open_database_connection(self.database_url)
```

<!-- not executed: requires an undefined open_database_connection helper -->
<!-- pytest.mark.skip -->
```python
# AFTER: __init__ calls open_database_connection directly; _connect removed
class ReportGenerator:
    def __init__(self, database_url: str):
        self.connection = open_database_connection(database_url)
```
