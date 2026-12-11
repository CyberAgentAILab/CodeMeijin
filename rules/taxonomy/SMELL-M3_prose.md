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
