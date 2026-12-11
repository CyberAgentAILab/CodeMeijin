<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-C4: Deep Call Chain

**Severity:** CRITICAL — Never commit; fix immediately.

**Trigger:** A call chain passes through one or more pure delegators, functions that exist only to forward a call, before reaching the code that does real work, spanning `chain_limit` or more functions in total.

**Threshold:** `rules/python.json` sets `chain_limit` to 3, and the checker reports it; `rules/typescript.json` sets `chain_limit` to 3, and a reviewer checks it.

**How to fix:** Flatten the chain into one orchestrator that calls the utility functions directly. See [T4: Call Chain Flattening](../transformations/T4.md).

Identify which functions perform real work, and name each intermediate result in the orchestrator.

```python
def run(data):
    return stage_one(data)       # delegates

def stage_one(data):
    return stage_two(data)       # delegates

def stage_two(data):
    return [x * 2 for x in data] # finally, actual work — 3 levels deep


assert run([1, 2, 3]) == [2, 4, 6]
```

**Why it's harmful:** Understanding `run()` requires reading 3 function bodies across potentially 3 files. Functions A and B add no value — they are pure indirection that violates the flat orchestration principle.

**Real-world example:**

<!-- not executed: requires an undefined open_database_connection helper -->
<!-- pytest.mark.skip -->
```python
# __init__ delegates to _connect, which only wraps open_database_connection
class ReportGenerator:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self._connect()          # delegates — adds nothing

    def _connect(self):
        self.connection = open_database_connection(self.database_url)
```

**Guideline:** [Principle](../principles/function_design.md#function-composition-and-orchestration) — examples: [Python](../python/coding/function_design.md#avoid-deep-call-chains) | [TypeScript](../typescript/coding/function_design.md#avoid-deep-call-chains)
