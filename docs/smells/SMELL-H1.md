<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-H1: Excessive Arguments

**Severity:** HIGH — Fix before merging.

**Trigger:** A function takes more than `parameter_limit` parameters.

**Threshold:** `rules/python.json` sets `parameter_limit` to 5, and the checker reports it; `rules/typescript.json` sets `parameter_limit` to 5, and a reviewer checks it.

**How to fix:** Split the function by responsibility, or extract an operation applied to each argument alike as a single-argument utility. See [T14: Function Decomposition by Responsibility](../transformations/T14.md) or [T12: Independent Operation Extraction](../transformations/T12.md).

Split by responsibility when many parameters signal that the function does too much. Extract a single-argument utility when the same operation processes each argument independently, and call it once per argument from the orchestrator.

**Note — the boundary with SMELL-H6:** the two fixes above pull against SMELL-H6 (artificial parameter grouping): "split" is always safe, but bundling the parameters into a config/options object to duck under the limit is exactly what H6 forbids, so it fixes nothing. Use this heuristic to choose the fix:

- **Group into a record only when** the fields are *always* constructed together and consumed together — same shape, same lifetime, passed as a unit through the code (a real domain concept like `Point(x, y, z)` or `DateRange(start, end)`). Then it is one parameter, not a grouping hack, and no smell applies.
- **Split by responsibility when** the parameters fall into subsets used by different phases of the work — that is the function doing too much (SMELL-H4), and each subset becomes its own function.
- **When neither a real record nor a split exists,** keep the parameters explicit, do not invent a config object, and escalate the function to the user. The function still violates H1. The [`quality-fix` skill](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md#on-demand-sweeps-in-claude-code-quality-fix-skill) escalates H1 on a public API to the user for this reason (the skip-and-escalate behavior is specified in its `.claude/skills/quality-fix/SKILL.md`).

<!-- not executed: signature-only illustration -->
<!-- pytest.mark.skip -->
```python
def process_file(input_path, output_path, delimiter, encoding,
                 skip_rows, max_rows, validate, transform):  # 8 args — VIOLATION
    pass
```

**Why it's harmful:** Each added parameter multiplies the combinations of input states the function can receive, so the space that must be reasoned about and tested grows exponentially — verifying the function's behavior and reading it at a glance become far harder. A function that demands many inputs can also only be called where all of those inputs are already available, so the more parameters it takes, the fewer contexts can satisfy it — reducing reusability. (Callers must also remember argument order, making incorrect calls likely.) Many parameters often signal the function is doing too much.

**Guideline:** [Principle](../principles/function_design.md#function-arguments-limits) — examples: [Python](../python/coding/function_design.md#function-arguments-limits) | [TypeScript](../typescript/coding/function_design.md#function-arguments-limits)
