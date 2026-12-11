<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# Transformations

Each transformation is a rewrite, with working before/after code in Python and TypeScript. The **Fixes** column names the rules whose fix it is; a transformation no active rule calls for is still a rewrite worth knowing. Every transformation has a page of its own, so a reader who follows a fix opens only that fix.

`uv run python -m rule_documents` generates these pages. Each page's heading, its `**Trigger:**` paragraph and its `**See smell:**` paragraph come from `rules/quality_rules.json`. The rest of the page comes from `rules/transformations/T<N>_prose.md`, and the text above the table below comes from `rules/transformations_prose.md`. To change a page, edit those files and run the command again.

| ID | Transformation | Trigger | Fixes |
|----|----|----|----|
| [T1](T1.md) | Long Function Decomposition | A function body holds more statements than its limit, or performs more than one distinct responsibility. | [C1](../smells/SMELL-C1.md), [H4](../smells/SMELL-H4.md) |
| [T2](T2.md) | Nested Loop Extraction | A loop sits directly inside another loop. | — |
| [T3](T3.md) | Deep Nesting Flattening | Control flow is nested as deep as the nesting limit. | [H2](../smells/SMELL-H2.md) |
| [T4](T4.md) | Call Chain Flattening | A call chain delegates through as many functions as its limit before reaching real work. | [C4](../smells/SMELL-C4.md) |
| [T5](T5.md) | Member Variable Elimination | Mutable state is shared between the methods of a class. | [C3](../smells/SMELL-C3.md) |
| [T6](T6.md) | Config Object Decomposition | A configuration object bundles unrelated parameters across several functions. | [H6](../smells/SMELL-H6.md) |
| [T7](T7.md) | Variable Purpose Drift Fix | A variable is reassigned with a different meaning. | [H3](../smells/SMELL-H3.md) |
| [T8](T8.md) | Deep Inheritance Flattening | A class hierarchy is deeper than the inheritance limit. | [H5](../smells/SMELL-H5.md) |
| [T9](T9.md) | Type Dispatch Separation | A function inspects an argument's runtime type to choose behavior. | [M2](../smells/SMELL-M2.md) |
| [T10](T10.md) | Control Flag Removal | A boolean argument selects between two unrelated logic paths. | [H8](../smells/SMELL-H8.md) |
| [T11](T11.md) | Magic Value Extraction | A literal value appears where a name would tell the reader what it means. | [M4](../smells/SMELL-M4.md) |
| [T12](T12.md) | Independent Operation Extraction | A function applies the same operation to several independent arguments. | [H1](../smells/SMELL-H1.md) |
| [T13](T13.md) | Partial Object Usage Fix | A function accepts a large object but reads only a few of its fields. | [H6](../smells/SMELL-H6.md) |
| [T14](T14.md) | Function Decomposition by Responsibility | A function's parameter count signals that it does too much. | [H1](../smells/SMELL-H1.md) |
| [T15](T15.md) | Comment Content Clarification | A comment explains what the code does or how, instead of why. | [M6](../smells/SMELL-M6.md) |
| [T16](T16.md) | Guard Expression to Early Returns | Guard or validation logic is written as a ternary or as a branch chain that only assigns. | [H10](../smells/SMELL-H10.md) |
| [T17](T17.md) | Schema-Keyed Dict to Record Conversion | A function returns a dict whose keys are a fixed code-time schema. | [H11](../smells/SMELL-H11.md) |
