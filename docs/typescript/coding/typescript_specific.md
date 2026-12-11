# TypeScript Specific Guidelines

This document covers TypeScript-specific best practices, type system usage, and language-specific patterns that enhance code quality and maintainability.

## Strict TypeScript Configuration

**MANDATORY COMPILER SETTINGS** - These strict settings are required for all projects:

```json
{
    "compilerOptions": {
        "strict": true,                     // Enable all strict type checks
        "noUnusedLocals": true,             // Report unused local variables
        "noUnusedParameters": true,         // Report unused function parameters
        "exactOptionalPropertyTypes": true, // Strict optional property checking
        "noImplicitReturns": true,          // All code paths must return a value
        "noFallthroughCasesInSwitch": true, // No fallthrough cases in switch
        "noUncheckedIndexedAccess": true,   // Strict array/object access
        "allowUnusedLabels": false,         // No unused labels
        "allowUnreachableCode": false,      // No unreachable code
        "noImplicitOverride": true,         // Explicit override annotations
        "noPropertyAccessFromIndexSignature": true
    }
}
```

**Enforcement Rules:**

- **Any project without these settings is a violation** that must be fixed immediately
- **No bypassing strict checks** with `// @ts-ignore` or `any` types
- **Use type assertions only when absolutely necessary** and with explicit justification
- **All type errors must be resolved** - no shipping code with TypeScript errors

## Explicit Type Annotations

**MANDATORY TYPE DECLARATIONS** - All functions must have explicit type annotations:

- **All function parameters MUST have explicit types**
- **All function return types MUST be explicitly declared**
- **No relying on type inference for public APIs**
- **Interface definitions for all object shapes**

**Examples:**

**Avoid this (missing type annotations):**
```typescript
// Bad: No return type, some parameters missing types
function processUserData(userData, config?: object) {
    return { ...userData, processed: true };
}

// Bad: Return type inferred
const users = getAllUsers();

// Bad: Function signature unclear
const validator = (input) => input.length > 0;
```

**Prefer this (explicit type annotations):**
```typescript
interface UserData {
    name: string;
    email: string;
    age?: number;
}

interface ProcessingConfig {
    validateEmail: boolean;
    normalizeNames: boolean;
}

interface ProcessedUserData extends UserData {
    processed: boolean;
    timestamp: string;
}

// Good: All types explicit
function validateAndEnrichUser(
    userData: UserData,
    config?: ProcessingConfig
): ProcessedUserData {
    return {
        ...userData,
        processed: true,
        timestamp: new Date().toISOString()
    };
}

// Good: Explicit return type
function getAllUsers(): Promise<UserData[]> {
    return fetch('/api/users').then(response => response.json());
}

// Good: Function signature clear
const validator = (input: string): boolean => input.length > 0;
```

## Interface vs Type Aliases

**INTERFACE PREFERENCE** - Use interfaces for object shapes, type aliases for computed types:

**Use interfaces for:**

- Object type definitions
- Class contracts
- Extensible type definitions
- Public APIs

**Use type aliases for:**

- Union types
- Computed types
- Complex type transformations
- Primitive type aliases

**Examples:**

```typescript
// ✅ Use interfaces for object shapes
interface UserProfile {
    readonly id: string;
    name: string;
    email: string;
    preferences: UserPreferences;
}

interface UserPreferences {
    theme: 'light' | 'dark';
    notifications: boolean;
}

// ✅ Use type aliases for unions and computed types
type Theme = 'light' | 'dark' | 'system';
type Status = 'pending' | 'approved' | 'rejected';
type UserRole = 'admin' | 'user' | 'moderator';

// ✅ Use type aliases for mapped types
type PartialUserProfile = Partial<UserProfile>;
type RequiredPreferences = Required<UserPreferences>;

// ✅ Use type aliases for complex computations
type EventHandler<T> = (event: T) => void;
type AsyncFunction<T, R> = (input: T) => Promise<R>;
```

**Benefits:**

- **Clear intent**: Interface = object structure, Type = computed/union
- **Better extensibility**: Interfaces can be extended and merged
- **Consistent patterns**: Predictable usage across codebase
- **Better error messages**: TypeScript provides clearer errors for interfaces

## Generic Usage Guidelines

**RESTRAINED GENERIC USAGE** - Use generics judiciously and with clear constraints:

**Use generics when:**

- Creating reusable utility functions
- Building type-safe containers or wrappers
- Implementing polymorphic behavior
- Working with unknown data structures that maintain type relationships

**Avoid generics when:**

- The type is always the same
- Adding unnecessary complexity
- Creating overly abstract code
- Generic constraints become more complex than the implementation

**Examples:**

**Good generic usage:**
```typescript
// Good: Clear utility function with constrained generic
function pick<T, K extends keyof T>(obj: T, keys: K[]): Pick<T, K> {
    const result = {} as Pick<T, K>;
    for (const key of keys) {
        result[key] = obj[key];
    }
    return result;
}

// Good: Type-safe wrapper with meaningful constraint
interface ApiResponse<T> {
    data: T;
    status: 'success' | 'error';
    message: string;
}

function handleApiResponse<T>(response: ApiResponse<T>): T | null {
    return response.status === 'success' ? response.data : null;
}

// Good: Clear generic constraint
interface Repository<T extends { id: string }> {
    findById(id: string): Promise<T | null>;
    save(entity: T): Promise<T>;
    delete(id: string): Promise<void>;
}
```

**Avoid unnecessary generics:**
```typescript
// ❌ Bad: Generic adds no value
function logMessage<T>(message: T): void {
    console.log(message);
}

// ✅ Good: Specific type is sufficient
function logMessage(message: string): void {
    console.log(message);
}

// ❌ Bad: Overly complex generic
function process<T, U, V>(
    input: T,
    transformer: (x: T) => U,
    validator: (x: U) => V
): V {
    return validator(transformer(input));
}

// ✅ Good: Simpler, more focused functions
function transform<T, U>(input: T, transformer: (x: T) => U): U {
    return transformer(input);
}

function validate<T>(input: T, validator: (x: T) => boolean): boolean {
    return validator(input);
}
```

## Utility Types and Type Guards

**BUILT-IN UTILITY TYPES** - Leverage TypeScript's built-in utilities for common patterns:

```typescript
interface User {
    id: string;
    name: string;
    email: string;
    age?: number;
}

// ✅ Use built-in utility types
type CreateUserRequest = Omit<User, 'id'>;
type UpdateUserRequest = Partial<Pick<User, 'name' | 'email' | 'age'>>;
type UserKeys = keyof User;
type RequiredUser = Required<User>;

// ✅ Custom utility types for domain-specific needs
type NonNullable<T> = T extends null | undefined ? never : T;
type AsyncReturnType<T> = T extends (...args: any[]) => Promise<infer R> ? R : never;
```

**TYPE GUARDS** - Create safe type checking functions:

```typescript
// ✅ Simple type guards
function isString(value: unknown): value is string {
    return typeof value === 'string';
}

function isNumber(value: unknown): value is number {
    return typeof value === 'number' && !isNaN(value);
}

// ✅ Object type guards
function isUser(value: unknown): value is User {
    return (
        typeof value === 'object' &&
        value !== null &&
        'id' in value &&
        'name' in value &&
        'email' in value &&
        typeof (value as User).id === 'string' &&
        typeof (value as User).name === 'string' &&
        typeof (value as User).email === 'string'
    );
}

// ✅ Array type guards
function isUserArray(value: unknown): value is User[] {
    return Array.isArray(value) && value.every(isUser);
}

// Usage
function validateAndEnrichUsers(data: unknown): ProcessedUserData[] {
    if (!isUserArray(data)) {
        throw new Error('Invalid user data format');
    }

    // TypeScript knows `data` is User[] here
    return data.map(user => ({
        ...user,
        processed: true,
        timestamp: new Date().toISOString()
    }));
}
```

**READONLY RECORDS** - Declare that a record cannot change. Mark every field `readonly`, and use `ReadonlyArray` and `ReadonlyMap` for container fields. A `readonly` array field alone still allows `push`. See [State Modeling](../../principles/state_modeling.md#time-axis-close-it-by-declaration).

```typescript
interface Article {
    readonly title: string;
    readonly tags: ReadonlyArray<string>;
}

const article: Article = { title: 'Plan', tags: ['design'] };

article.title = 'Other';    // ❌ TypeScript error: 'title' is read-only
article.tags.push('urgent'); // ❌ TypeScript error: no 'push' on ReadonlyArray

// ✅ A state change produces a new value
const renamed: Article = { ...article, title: 'Final plan' };
```

`readonly` blocks writes through the `Article` type only. It does not make the object itself unchangeable. Another reference to the same array can still write to it. TypeScript also accepts an `Article` where a type with mutable fields is expected, and it does no check at run time. So the record must own its containers: copy each array or map that a caller passes in when you build the record. Use `Object.freeze` where you need a check at run time. `Object.freeze` is shallow, so freeze each container field as well.

```typescript
const tags: string[] = ['design'];
const aliased: Article = { title: 'Plan', tags };
tags.push('urgent');  // ⚠️ compiles, and aliased.tags changes too

function makeArticle(title: string, tags: ReadonlyArray<string>): Article {
    return { title, tags: [...tags] };  // ✅ the copy belongs to the record
}
```

**DISCRIMINATED UNIONS** - Give each state its own type, and join the types with a literal `kind` field. A field that only one state needs exists only on that state's type, and a function states in its signature which state it accepts. See [State Modeling](../../principles/state_modeling.md#one-type-per-state).

```typescript
// ❌ Avoid: one type for every state; most flag combinations mean nothing
interface LooseArticle {
    readonly title: string;
    readonly isPublished: boolean;
    readonly reviewer?: string;
    readonly url?: string;
}

// ✅ Prefer: one type per state
interface Draft {
    readonly kind: 'draft';
    readonly title: string;
}

interface InReview {
    readonly kind: 'inReview';
    readonly title: string;
    readonly reviewer: string;
}

interface Published {
    readonly kind: 'published';
    readonly title: string;
    readonly url: string;
}

type ArticleState = Draft | InReview | Published;

// Only a draft can be sent to review; a call with another state is a type error
function sendToReview(article: Draft, reviewer: string): InReview {
    return { kind: 'inReview', title: article.title, reviewer };
}
```

## Null Safety and Optional Properties

**STRICT NULL HANDLING** - Handle null/undefined values explicitly:

```typescript
// ✅ Use optional properties appropriately
interface UserSettings {
    theme: 'light' | 'dark';
    notifications: boolean;
    customColors?: string[];  // Optional because not all users customize
}

// ✅ Handle null/undefined explicitly
function getUserDisplayName(user: User | null): string {
    if (user === null) {
        return 'Anonymous';
    }

    // Explicit null checking for optional properties
    return user.name || 'Unnamed User';
}

// ✅ Use nullish coalescing and optional chaining
function getThemeColor(settings: UserSettings | null): string {
    return settings?.customColors?.[0] ?? '#ffffff';
}

// ✅ Validate before accessing array elements (with noUncheckedIndexedAccess)
function getFirstUser(users: User[]): User | null {
    const firstUser = users[0];  // TypeScript: User | undefined
    return firstUser ?? null;
}

function safeArrayAccess<T>(array: T[], index: number): T | null {
    return index >= 0 && index < array.length ? array[index] : null;
}
```

## Enum Best Practices

**CONST ASSERTIONS OVER ENUMS** - Prefer const assertions for better type safety:

**Avoid traditional enums:**
```typescript
// ❌ Avoid: Traditional enum
enum UserRole {
    Admin = 'admin',
    User = 'user',
    Moderator = 'moderator'
}
```

**Prefer const assertions:**
```typescript
// ✅ Prefer: Const assertion with union type
const USER_ROLE = {
    ADMIN: 'admin',
    USER: 'user',
    MODERATOR: 'moderator'
} as const;

type UserRole = typeof USER_ROLE[keyof typeof USER_ROLE];

// ✅ Or simple union type
type UserRole = 'admin' | 'user' | 'moderator';

// ✅ With validation function
function isValidUserRole(role: string): role is UserRole {
    return role === 'admin' || role === 'user' || role === 'moderator';
}

// Usage
function assignRole(userId: string, role: UserRole): void {
    // TypeScript ensures only valid roles are passed
    console.log(`Assigning ${role} to user ${userId}`);
}

// Type-safe access
assignRole('123', USER_ROLE.ADMIN);  // ✅ Type-safe
assignRole('123', 'invalid');        // ❌ TypeScript error
```

**Benefits:**

- **Better tree shaking**: Const assertions are eliminated if unused
- **No reverse mapping**: Eliminates confusing enum behavior
- **More predictable**: Works like regular JavaScript objects
- **Better type inference**: TypeScript provides better completion

**EXHAUSTIVE SWITCH** - Handle every member of a union, and let the compiler prove it. After the last handled member, assign the value to `never`. When a new member is added to the union, the compiler reports each `switch` that does not handle it. A `default` branch that returns a fallback value hides the new member instead. See [State Modeling](../../principles/state_modeling.md#handle-every-member-of-a-closed-set).

```typescript
type UserRole = 'admin' | 'user' | 'moderator';

function roleLabel(role: UserRole): string {
    switch (role) {
        case 'admin':
            return 'Administrator';
        case 'user':
            return 'User';
        case 'moderator':
            return 'Moderator';
        default: {
            // ✅ A compile error here when a member is not handled above
            const unreachable: never = role;
            throw new Error(`Unhandled role: ${String(unreachable)}`);
        }
    }
}

// ❌ Avoid: a new role silently gets the fallback label
function roleLabelWithFallback(role: UserRole): string {
    switch (role) {
        case 'admin':
            return 'Administrator';
        default:
            return 'User';
    }
}
```

## Error Handling Patterns

**TYPE-SAFE ERROR HANDLING** - Use discriminated unions for error handling:

```typescript
// ✅ Result pattern with discriminated unions
type Result<T, E = Error> =
    | { success: true; data: T }
    | { success: false; error: E };

// ✅ Custom error types
interface ValidationError {
    type: 'validation';
    field: string;
    message: string;
}

interface NetworkError {
    type: 'network';
    status: number;
    message: string;
}

type ApiError = ValidationError | NetworkError;

// ✅ Type-safe error handling functions
async function fetchUser(id: string): Promise<Result<User, ApiError>> {
    try {
        const response = await fetch(`/api/users/${id}`);

        if (!response.ok) {
            return {
                success: false,
                error: {
                    type: 'network',
                    status: response.status,
                    message: `Failed to fetch user: ${response.statusText}`
                }
            };
        }

        const userData = await response.json();

        if (!isUser(userData)) {
            return {
                success: false,
                error: {
                    type: 'validation',
                    field: 'user',
                    message: 'Invalid user data format'
                }
            };
        }

        return { success: true, data: userData };
    } catch (error) {
        return {
            success: false,
            error: {
                type: 'network',
                status: 0,
                message: error instanceof Error ? error.message : 'Unknown error'
            }
        };
    }
}

// ✅ Type-safe error handling usage
async function displayUser(id: string): Promise<void> {
    const result = await fetchUser(id);

    if (!result.success) {
        // TypeScript knows this is an error
        switch (result.error.type) {
            case 'validation':
                console.error(`Validation error in ${result.error.field}: ${result.error.message}`);
                break;
            case 'network':
                console.error(`Network error ${result.error.status}: ${result.error.message}`);
                break;
        }
        return;
    }

    // TypeScript knows this is successful data
    console.log(`User: ${result.data.name}`);
}
```

## Performance and Compilation

**COMPILATION OPTIMIZATION** - Structure code for optimal TypeScript performance:

**Module Structure:**
```typescript
// ✅ Avoid deep dependency chains
// Instead of: A imports B imports C imports D
// Prefer: A imports B, A imports C, A imports D

// ✅ Use barrel exports sparingly
// export * from './module1';  // Only for related, small modules
// export * from './module2';

// ✅ Prefer direct imports
import { specificFunction } from './specificModule.js';
// Instead of: import { specificFunction } from './index.js';
```

**Type Organization:**
```typescript
// ✅ Group related types in dedicated files
// types/user.ts
export interface User {
    id: string;
    name: string;
    email: string;
}

export interface UserPreferences {
    theme: Theme;
    notifications: boolean;
}

// types/api.ts
export interface ApiResponse<T> {
    data: T;
    status: 'success' | 'error';
    message: string;
}

// ✅ Use triple-slash directives sparingly
/// <reference types="node" />
// Only when absolutely necessary for ambient declarations
```

**Benefits:**

- **Faster compilation**: Reduced type checking overhead
- **Better IDE performance**: Quicker autocomplete and error checking
- **Clearer dependencies**: Explicit imports show relationships
- **Easier debugging**: Simpler module resolution paths