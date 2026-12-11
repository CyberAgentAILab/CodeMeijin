<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H5: Deep Inheritance

**Severity:** HIGH — Fix before merging.

**Trigger:** A class hierarchy has more than `depth_limit` levels of inheritance.

**Threshold:** `rules/python.json` sets `depth_limit` to 2, and a reviewer checks it; `rules/typescript.json` sets `depth_limit` to 2, and a reviewer checks it.

**How to fix:** Flatten the hierarchy to at most `depth_limit` levels, and prefer composition over inheritance. See [T8: Deep Inheritance Flattening](../transformations/T8.md).

Extract shared behavior into standalone functions or mixins and call them explicitly.

A grandparent → parent → child → grandchild chain is the shortest hierarchy that violates the rule.

```python
class Animal:
    def breathe(self): ...

class Mammal(Animal):
    def regulate_temperature(self): ...

class Dog(Mammal):
    def bark(self): ...

class Labrador(Dog):  # ← 4 levels deep — VIOLATION
    def fetch(self): ...


assert isinstance(Labrador(), Animal)
assert issubclass(Labrador, Dog)
```

```typescript
class Animal {
    breathe(): void { /* ... */ }
}

class Mammal extends Animal {
    regulateTemperature(): void { /* ... */ }
}

class Dog extends Mammal {
    bark(): void { /* ... */ }
}

class Labrador extends Dog {  // ← 4 levels deep — VIOLATION
    fetch(): void { /* ... */ }
}
```

**Why it's harmful:** Deep hierarchies couple behavior across many layers. A change to a base class can ripple through all descendants unpredictably. Readers must trace the full chain to understand what any method does.

**Guideline:** [Principle](../principles/code_structure.md#when-to-use-classes) — examples: [Python](../python/coding/code_structure.md#when-to-use-classes) | [TypeScript](../typescript/coding/code_structure.md#when-to-use-classes)
