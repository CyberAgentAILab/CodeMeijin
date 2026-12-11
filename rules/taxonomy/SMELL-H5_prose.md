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
