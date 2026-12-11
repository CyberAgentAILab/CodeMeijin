<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-C3: Mutable Member State

**Severity:** CRITICAL — Never commit; fix immediately.

**Trigger:** A class member is assigned or mutated outside the construction phase, by reassignment, item assignment, augmented assignment or a mutating call.

**How to fix:** Set each member once at construction; return data from methods and pass it on as an explicit argument. See [T5: Member Variable Elimination](../transformations/T5.md).

If no shared constants remain, dissolve the class into standalone functions. For memoization, do not hand-roll a mutable cache member — use `functools.cache` / `functools.lru_cache` on a function instead. When `functools.cache` is unsuitable because the cache must live and die with a single run (a per-run / per-instance cache, not a process-global one), use [build-then-freeze](../transformations/T5.md#sub-pattern-build-then-freeze-per-run-cache): accumulate in local variables inside a builder, then return a readonly value.

The construction phase is `__init__` (or dataclass `__post_init__`) in Python and the constructor in TypeScript. All of these count as mutation:

- attribute reassignment — `self.value = ...`
- item assignment — `self.settings["key"] = ...`
- augmented assignment — `self.count += 1`
- calling a mutating method on a member — `self.items.append(...)`, `self.cache.update(...)`

Member variables must be constant: set once at construction, never modified afterwards.

```python
class ApiClient:
    def __init__(self):
        self.settings: dict[str, object] = {}

    def configure_endpoint(self, host, port, timeout):
        self.settings["base_url"] = f"{host}:{port}"  # ← VIOLATION: item assignment
        self.settings["timeout"] = timeout            # ← VIOLATION: item assignment

    def configure_security(self, use_tls, cert_path):
        self.settings["use_tls"] = use_tls            # ← VIOLATION: item assignment
        self.settings["cert_path"] = cert_path        # ← VIOLATION: item assignment
```

The worst form is **member variable communication** — members that are `None` at construction, assigned by one method, and read by another:

```python
class Processor:
    def __init__(self):
        self.temp_data = None   # mutable state set by method A, read by method B

    def load(self, source):
        self.temp_data = fetch(source)  # ← VIOLATION: reassignment outside __init__

    def process(self):
        return transform(self.temp_data)  # depends on load() having run


fetch = lambda source: source * 2
transform = lambda data: data + 1
processor = Processor()
processor.load(10)
assert processor.process() == 21
```

```typescript
declare function loadFromSource(source: string): string;
declare function processString(data: string): string;

class Processor {
    private tempData: string | null = null;  // mutable state set by load(), read by process()

    load(source: string): void {
        this.tempData = loadFromSource(source);  // ← VIOLATION: reassignment outside constructor
    }

    process(): string {
        return processString(this.tempData!);  // hidden dependency on load()
    }
}
```

**Why it's harmful:**

- **Breaks referential transparency.** When members are constant, every method is referentially transparent with respect to the instance: a call like `client.configure_endpoint(host, port, timeout)` is a function of its arguments plus values fixed at construction, so the expression can be replaced by its value without changing program behavior. Once a member is mutated, the same call expression yields different results depending on which methods ran before it — call order becomes a hidden input, and readers can no longer reason about any method by reading only that method.
- **A mutable container member is an unbounded state space.** `ApiClient` above looks like it has one member, but `settings` is a `dict[str, object]` written from multiple methods — in effect an open-ended set of state variables. Which keys exist at any moment depends on the full call history, which is far harder to track than a fixed set of typed, constant members. See [Data Shapes](../principles/data_shapes.md) for the general records-vs-mappings rule.
- **Implicit call-order contracts.** Methods only work if other methods ran first. Unit-testing any method in isolation is impossible, and parallel calls can corrupt state.

**Guideline:** [Principle](../principles/code_structure.md#when-to-use-classes) — examples: [Python](../python/coding/code_structure.md#when-to-use-classes) | [TypeScript](../typescript/coding/code_structure.md#when-to-use-classes)
