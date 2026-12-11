<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# SMELL-M3: Missing Type Annotations

**Severity:** MEDIUM — Fix when touching the file.

**Trigger:** A function is missing a parameter type or a return type annotation.

**Applies to:** `rules/typescript.json` adopts it, and a reviewer checks it.

**How to fix:** Annotate every parameter and the return type explicitly.

```typescript
// VIOLATION: no explicit return type annotation
function processUserBefore(userData: Record<string, unknown>) {  // return type inferred, not declared
    return { ...userData, processed: true };  // return type not declared
}

// VIOLATION: return type inferred, not declared
function calculateTotalBefore(items: Array<{ price: number }>) {
    return items.reduce((sum, item) => sum + item.price, 0);
}
```

**Why it's harmful:** The contract is not visible at the signature, so a reader must read the body to learn what the function returns. A change in the body can silently change the inferred return type, and every caller then receives the new type without any warning.

```typescript
interface UserData { name: string; email: string; }
interface ProcessedUser extends UserData { processed: boolean; }

function markAsProcessed(userData: UserData): ProcessedUser {
    return { ...userData, processed: true };
}

function calculateTotal(items: Array<{ price: number }>): number {
    return items.reduce((sum, item) => sum + item.price, 0);
}
```

**Guideline:** [TypeScript Function Design](../typescript/coding/function_design.md#type-annotations-for-all-functions)
