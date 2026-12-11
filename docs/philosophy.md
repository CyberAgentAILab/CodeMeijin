# Engineering Philosophy

## What Is "Code as an Asset"?

Code is written once but read, used, and modified many times. The difference between code that becomes a burden and code that becomes an asset lies in **who can use it, and for how long**.

**Asset code is code that multiple stakeholders can understand, trust, and reuse.**

This definition has four components. The last column names the sub-characteristic of maintainability, the [Goal](./principles/goal.md) of these guidelines, that each one maps to.

| Component | Meaning | Without it | ISO/IEC 25010 |
|-----------|---------|------------|---------------|
| **Readable** | Anyone in the intended audience can understand the intent | No one touches it | Analysability |
| **Trustworthy** | Behavior is verified by tests; users can rely on it | Fear of reuse | Testability |
| **Safely changeable** | Modifications can be confirmed not to break anything | Changes cause cascading failures | Modifiability |
| **Independently valuable** | Partial pieces stand on their own as APIs | All-or-nothing: failure = total loss | Modularity, reusability |

## Who Reads Your Code?

The code you write with these guidelines has three distinct audiences, each with different needs:

### External Users (OSS Publication)

When code is published as OSS, external users need to understand and extend it without any help from the author. Cryptic code—no matter how innovative the algorithm—goes unused.

### Integrating Engineers (Productization)

When code is applied to a product, engineers outside the original team need to integrate it. Well-structured code with clear APIs reduces this from a months-long effort to weeks. Poor structure makes integration impractical regardless of the code's quality.

### Teammates and Future Self (Continuity)

The most frequent audience is often yourself six months from now, or a teammate building on your work. The original context is gone; only the code and its tests remain.

**Writing for all three audiences simultaneously is not extra work—it is the minimum standard for code that creates lasting value.**

## Tests Are the Foundation of Trust

Code without tests can be read, but not safely reused or changed.

- **Unit tests** verify that individual functions behave correctly in isolation
- **Integration tests** verify that components work together correctly

When something breaks, integration tests isolate the problem. Without them, every change requires re-validating the entire system from scratch.

For consumers of your code—whether an engineer integrating an algorithm or a developer building on your implementation—the presence of tests is the difference between "I can use this confidently" and "I have to understand everything before I touch anything."

**Tests are not documentation of correctness. They are the mechanism that makes correctness transferable.**

## Four Principles in Practice

These values map directly to the project guidelines:

### 1. Readability → Function Design and Naming

Clear function names, single responsibilities, and flat orchestration structure (see [function design principles](./principles/function_design.md)) make code readable to all three audiences without requiring the author to explain it.

### 2. Trustworthiness → Testing

Unit tests validate individual components. Integration tests validate their composition. Both are necessary; neither is optional for production-grade code.

### 3. Safe Changeability → Module Organization and Testing

Dependencies that point one way keep a change inside the module it touches (see [module organization](./principles/module_organization.md)). Tests confirm that the change broke nothing outside it.

### 4. Independent Value → Function Composition

The orchestrator/utility pattern ensures every function stands on its own. Utilities that do one thing well can be reused across features, integrated into other projects, or published as standalone tools. Because functions were designed to stand alone, any piece can be extracted and reused even when the overall approach didn't work.

## Complexity Is the Core Enemy

Good engineering is not about following rules for their own sake. It is about keeping two forces low as a codebase grows — the two forces classical module design names **coupling** and **cohesion**:

**Structural complexity (coupling)** grows with the dependency edges between functions. N functions admit at most N(N-1)/2 edges — 45 for just 10 functions. Real code is far sparser than that ceiling, but without deliberate boundaries it drifts toward it, and then a change to any function can cascade unpredictably. What keeps coupling manageable is not only *how many* edges exist but their *direction*: dependencies that point one way and never form cycles stay easy to change.

**Cognitive load** is the working memory a reader must hold to understand or call a piece of code. A function that does one thing and is well-named — high **cohesion** — has O(1) cognitive load: the name tells you everything. A function that does several things has cognitive load proportional to its size: you must read all of it. That sentence is an intuition, not a measure; [Cognitive Load](./principles/cognitive_load.md) turns it into an operational definition that assigns a number to a given piece of code, which is what lets the limits below be derived rather than stipulated.

Every guideline in this project — function size limits, argument limits, flat call chains, single responsibility, module boundaries — is a specific technique for keeping these two quantities low.

## Conclusion

Asset code is code written with the knowledge that someone else will need to understand it, trust it, and build on it—and that "someone else" might be you.

---

## Further Reading

- [Shared Principles](./principles/README.md) - Language-agnostic rules referenced by both language guides
- [Python Guidelines](./python/README.md) - Writing readable, maintainable Python code
- [TypeScript Guidelines](./typescript/README.md) - Modern TypeScript patterns, tooling, and best practices
