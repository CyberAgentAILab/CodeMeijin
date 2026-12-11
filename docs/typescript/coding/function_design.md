# Function Design Guidelines

This document covers best practices for designing clean, maintainable functions in TypeScript.

## Use Early Returns to Reduce Nesting

**Rule & rationale:** [Use Early Returns to Reduce Nesting](../../principles/function_design.md#use-early-returns-to-reduce-nesting).

TypeScript-specific example (`if/else if/else` chain vs. aggressive early returns):

**Avoid this:**

```typescript
function getValue(conditionA: boolean, conditionB: boolean): string {
    let value: string; // Or some default value
    if (conditionA) {
        value = 'a';
    } else if (conditionB) {
        value = 'b';
    } else {
        value = 'c';
    }
    return value;
}
```

**Prefer this (aggressive early returns):**

```typescript
function getValue(conditionA: boolean, conditionB: boolean): string {
    if (conditionA) {
        return 'a';
    }
    if (conditionB) {
        return 'b';
    }
    return 'c';
}
```

**Advanced example:**

```typescript
function routeAuthenticatedRequest(request: Request | null): string {
    // Guard clauses with early returns
    if (request === null) {
        return "Error: No request provided";
    }
    if (!request.isValid()) {
        return "Error: Invalid request";
    }
    if (!request.hasPermission()) {
        return "Error: Permission denied";
    }
    if (request.isCached()) {
        return request.getCachedResult();
    }

    // Main logic only executes if all conditions pass
    return request.process();
}
```

## Avoid Reassigning Variables (Prefer `const`)

**Core rule & rationale:** [Avoid Reassigning Variables to Different Purposes](../../principles/function_design.md#avoid-reassigning-variables-to-different-purposes).

In TypeScript, prefer `const`: create new, descriptively named variables instead of reusing old ones. This makes data flow clearer and prevents accidental mutations.

**Avoid this:**

```typescript
function buildSuffixedNumberString(number: number): string {
    // 'data' and 'result' are repeatedly reassigned, making them hard to follow.
    let data: number | string = number;
    let result: string = String(data);
    data = result + 'a';
    result = result + data;
    return result;
}
```

**Prefer this:**

```typescript
function buildSuffixedNumberString(number: number): string {
    // Each variable has a single, clear purpose.
    const numberAsString = String(number);
    const combinedString = numberAsString + numberAsString + 'a';
    return combinedString;
}
```

**TypeScript-specific benefits:**

- **Type narrowing works better** with `const` declarations
- **Compiler optimizations** are more effective with immutable bindings
- **Prevents accidental mutations** of complex objects
- **Better IntelliSense** support for type inference

### Exception: Same-Concept Transformation Pipelines

Per the [shared rule](../../principles/function_design.md#avoid-reassigning-variables-to-different-purposes), reassignment is acceptable when a variable represents the **same concept** progressively transformed — its meaning never changes, only its state. Prefer chaining or fresh `const`s, but a single `let` reassigned through such a pipeline is fine:

```typescript
// Acceptable: `records` always means "the records", just in successive states
let records = loadRecords(source);
records = dropEmptyRecords(records);
records = normalizeRecords(records);
return records;
```

This differs from the anti-pattern above, where the variable changes meaning at each step (number → string → length). Reach for descriptive intermediate names when a stage has distinct significance or you need to reference an earlier one.

## Use Descriptive, Unabbreviated Names

**Core rule & rationale:** [Use Descriptive, Unabbreviated Names](../../principles/function_design.md#use-descriptive-unabbreviated-names).

**Absolutely forbidden abbreviations (TypeScript):**

* `btn` → Use `button`, `submitButton`, `cancelButton`
* `img` → Use `image`, `userProfileImage`, `processedImage`
* `elem` → Use `element`, `htmlElement`, `targetElement`
* `arr` → Use `array`, `userArray`, `processedItems`
* `obj` → Use `object`, `userObject`, `configurationObject`
* `fn` → Use `function`, `callbackFunction`, `validatorFunction`
* `calc()` → Use `calculateTotal()`, `calculateTax()`
* `proc()` → Use `processData()`, `processPayment()`
* `val` → Use `value`, `inputValue`, `calculatedValue`
* `ctx` → Use `context`, `renderingContext`, `userContext`
* `cfg` → Use `config`, `databaseConfig`, `apiConfiguration`

**Required TypeScript naming patterns:**

- **Variables**: `descriptiveNoun` (e.g., `userProfileImage`, `calculationResult`)
- **Functions**: `verbDescriptiveNoun` (e.g., `calculateFinalValue`, `parseConfigurationFile`)
- **Booleans**: `isDescriptive` or `hasDescriptive` (e.g., `isValidConfiguration`, `hasRequiredFields`)
- **Types/Interfaces**: `PascalCase` descriptive names (e.g., `UserProfile`, `PaymentConfiguration`)
- **Enums**: `PascalCase` with descriptive values (e.g., `PaymentStatus.Processing`)

**Exception — single-expression scope** (see [principle](../../principles/function_design.md#exception-single-expression-scope)): short or single-letter names are allowed when the variable's binding and every use fit inside one expression — an expression-bodied arrow whose parameter is bound and used within that one expression (e.g. the callback to `map`/`filter`/`reduce`/`sort`). A block-bodied arrow (`u => { ... }`) introduces a statement block rather than a single expression and does **not** qualify — even when that block holds a single statement. Within a qualifying expression the parameter's form is not judged; even an abbreviation from the "absolutely forbidden" list above is acceptable there. That list applies only to statement-level bindings (variables, `for`/`for...of` targets, and the parameters of statement-bodied functions / block-bodied arrows).

```typescript
const squares = values.map(v => v * v);            // OK: expression-bodied arrow
const active = users.filter(u => u.isActive);      // OK
products.sort((a, b) => a.price - b.price);         // OK

const names = users.map(user => {                  // NOT `u => {...}` — block body is a statement block, not a single expression
    const trimmed = user.name.trim();
    return trimmed.toUpperCase();
});

for (const value of values) {                      // NOT `for (const v of values)` — statement-level loop
    runningTotal += value;
}
```

**TypeScript-specific naming:**

```typescript
// ❌ Avoid: Abbreviated and unclear
interface UsrCfg {
    nm: string;
    em: string;
}

function procUsr(u: UsrCfg): boolean {
    return u.nm.length > 0 && u.em.includes('@');
}

// ✅ Prefer: Descriptive and clear
interface UserConfiguration {
    name: string;
    email: string;
}

function validateUserConfiguration(userConfig: UserConfiguration): boolean {
    return userConfig.name.length > 0 && userConfig.email.includes('@');
}
```

## Follow the Single Responsibility Principle

**Rule & rationale:** [Single Responsibility Principle](../../principles/function_design.md#single-responsibility-principle).

TypeScript-specific example:

**Avoid this (function doing multiple things):**

```typescript
async function processUserDataAndSave(userData: unknown): Promise<string> {
    // 1. Validate data
    if (!userData || typeof userData !== 'object') {
        throw new Error('Invalid user data');
    }

    // 2. Transform data
    const user = userData as { name: string; email: string };
    const processedUser = {
        name: user.name.toUpperCase(),
        email: user.email.toLowerCase(),
        processed: true,
        timestamp: new Date().toISOString()
    };

    // 3. Save to database
    const response = await fetch('/api/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(processedUser)
    });

    if (!response.ok) {
        throw new Error('Failed to save user');
    }

    return "User processed and saved successfully";
}
```

**Prefer this (separate functions with single responsibilities):**

```typescript
interface UserData {
    name: string;
    email: string;
}

interface ProcessedUserData extends UserData {
    processed: boolean;
    timestamp: string;
}

/** Validate that the input contains required user fields. */
function validateUserData(userData: unknown): UserData {
    if (!userData || typeof userData !== 'object') {
        throw new Error('Invalid user data');
    }

    const user = userData as UserData;
    if (!user.name || !user.email) {
        throw new Error('Missing required user fields');
    }

    return user;
}

/** Transform raw user data into processed format. */
function transformUserData(userData: UserData): ProcessedUserData {
    return {
        name: userData.name.toUpperCase(),
        email: userData.email.toLowerCase(),
        processed: true,
        timestamp: new Date().toISOString()
    };
}

/** Save processed user data to the API. */
async function saveUserData(userData: ProcessedUserData): Promise<void> {
    const response = await fetch('/api/users', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(userData)
    });

    if (!response.ok) {
        throw new Error('Failed to save user');
    }
}

/** Main orchestration function that composes the individual steps. */
async function validateAndSaveUser(userData: unknown): Promise<string> {
    const validatedData = validateUserData(userData);
    const processedData = transformUserData(validatedData);
    await saveUserData(processedData);
    return "User processed and saved successfully";
}
```

**TypeScript-specific benefit:** narrower function scope allows for more precise typing (better type safety).

## Keep Functions and Classes Small

**Rule, size limits, counting methodology & rationale:** [Keep Functions and Classes Small](../../principles/function_design.md#keep-functions-and-classes-small).

The function-size limit of [SMELL-C1](../../smells/SMELL-C1.md) applies here; the examples below show how the statement count works in TypeScript.

### What Counts as One Statement

In TypeScript a step is a statement, and only statements **inside the function body**
count. [What Counts as One Step](../../principles/function_design.md#what-counts-as-one-step)
is the definition: it settles prose, nested definitions, and the constructs that are not
steps at all. The examples below apply it to TypeScript.

**Statements that COUNT:**

```typescript
function filterAndTransformActive(items: Item[]): ProcessedItem[] {  // signature — not a statement
    const result: ProcessedItem[] = [];                              // 1
    for (const item of items) {                                      // 2
        if (item.isValid()) {                                        // 3
            const processed = transform(item);                       // 4
            result.push(processed);                                  // 5
        }                                                            // closing brace — not a statement
    }
    return result;                                                   // 6
}
```
*6 statements, four short of the limit.*

**Documentation is free.** The same function, fully commented, still holds 6:

```typescript
/**
 * Process and transform valid items
 * @param items - List of items to process
 * @returns List of processed items
 */
function filterAndTransformActive(items: Item[]): ProcessedItem[] {
    // Initialize result array
    const result: ProcessedItem[] = [];

    // Process each valid item
    for (const item of items) {
        if (item.isValid()) {
            // Transform and collect
            const processed = transform(item);
            result.push(processed);
        }
    }

    return result;
}
```
*Still 6: the JSDoc, the three comments and the two blank lines are prose and layout, not
statements.*

**Wrapping is free.** A call that Prettier splits one argument per line is still one
statement, so a formatter can never carry a function over the limit.

**Enforcement:** a reviewer counts the statements. No rule in the ESLint configuration
measures this count. ESLint's `max-statements` is not this count: it charges an unbraced
`switch` case nothing for its statements, and it charges each `else if` one less.

For the full function-size scale and the encouragement of single-line functions, see the principle doc linked above.

**Examples of excellent single-line functions (TypeScript):**

```typescript
function calculateTax(amount: number): number {
    return amount * 0.08;
}

function getValidFiles(fileList: File[]): File[] {
    return fileList.filter(file => file.name.endsWith('.csv'));
}

function formatCurrency(amount: number): string {
    return `$${amount.toFixed(2)}`;
}

function isWeekend(date: Date): boolean {
    return date.getDay() === 0 || date.getDay() === 6;
}

function extractActiveUsers<T extends { isActive: boolean }>(users: T[]): T[] {
    return users.filter(user => user.isActive);
}
```

**TypeScript-specific benefit:** TypeScript can infer types precisely for simple single-line operations.

## Function Arguments Limits

**Rule, limits & rationale:** [Function Arguments Limits](../../principles/function_design.md#function-arguments-limits).

The limit of [SMELL-H1](../../smells/SMELL-H1.md) and the guidance against artificial parameter grouping apply here. The TypeScript-specific example below shows refactoring a too-many-arguments function into focused functions.

**Avoid this (too many arguments):**
```typescript
function processCsvFile(
    inputFile: string,
    outputFile: string,
    delimiter: string,
    encoding: string,
    skipRows: number,
    maxRows: number,
    shouldValidate: boolean,
    shouldTransform: boolean
): void {
    // 8 arguments - violation!
    // Implementation...
}
```

**AVOID this (artificial grouping - reduces flexibility):**
```typescript
interface ProcessingConfig {
    delimiter: string;
    encoding: string;
    skipRows: number;
    maxRows: number;
    shouldValidate: boolean;
    shouldTransform: boolean;
}

function processCsvFile(inputFile: string, outputFile: string, config: ProcessingConfig): void {
    // 3 arguments but poor design - creates system-wide dependencies!
    // Problem: If multiple parts of code use ProcessingConfig,
    // you cannot modify its structure without breaking other components
    // Implementation...
}
```

(See the principle doc above for why artificial grouping reduces flexibility.)

**Prefer this (split into focused functions):**
```typescript
function readCsvData(inputFile: string, encoding: string): string[] {
    // 2 arguments - focused on reading
    const fs = require('fs');
    const content = fs.readFileSync(inputFile, encoding);
    return content.split('\n');
}

function validateCsvData(data: string[], delimiter: string): string[] {
    // 2 arguments - focused on validation
    return data.filter(row => row.split(delimiter).length > 0);
}

function transformCsvData(data: string[]): string[] {
    // 1 argument - focused on transformation
    return data.map(row => row.toUpperCase());
}

function writeCsvData(data: string[], outputFile: string, encoding: string): void {
    // 3 arguments - focused on writing
    const fs = require('fs');
    fs.writeFileSync(outputFile, data.join('\n'), encoding);
}

function filterCsvRows(inputFile: string, outputFile: string, delimiter: string, encoding: string): void {
    // 4 arguments - main orchestration function
    const data = readCsvData(inputFile, encoding);
    const validatedData = validateCsvData(data, delimiter);
    const transformedData = transformCsvData(validatedData);
    writeCsvData(transformedData, outputFile, encoding);
}
```

## Function Arguments Must Accept Specific Types

**Core rule & rationale:** [Accept Specific Types (No Type-Based Dispatch)](../../principles/function_design.md#accept-specific-types-no-type-based-dispatch).

**TypeScript detection:** the violation shows up as type guards or `typeof` checks that branch on the input type (often behind a union type parameter). Any function with such type-based branching MUST be refactored so it only accepts one specific type; type conversion belongs in the caller.

**Exception:** a parser at an [input boundary](../../principles/input_boundaries.md). It types its parameter as `unknown`, not `any`, and every path returns one single output type or throws. Type guards in such a parser are allowed:

```typescript
function parseIntegerField(value: unknown, fieldName: string): number {
    if (typeof value === 'number' && Number.isInteger(value)) {
        return value;
    }
    if (typeof value === 'string' && /^-?\d+$/.test(value)) {
        return Number(value);
    }
    throw new Error(`${fieldName} is not an integer: ${JSON.stringify(value)}`);
}
```

**Exception:** inspecting a [variant of a named family](../../principles/function_design.md#exception-inspecting-a-variant-of-a-named-family). The parameter uses a named type for the family, usually a named discriminated union such as `type Shape = Circle | Square`. The parameter may also accept an absent value, as in `Shape | undefined` or `Shape | null`. The function can narrow a present shape with `switch (shape.kind)` or a type guard. Every path returns a value under one output type or throws. The output type may also include `undefined` or `null`. Dispatch on variants listed directly in the parameter's type (`shape: Circle | Square`) remains a violation.

**Avoid this (multiple type handling):**
```typescript
function processData(data: unknown[]): number {
    // Bad: Handles multiple input types internally
    if (typeof data[0] === 'string') {
        return data.length; // String array logic
    } else if (typeof data[0] === 'number') {
        return (data as number[]).reduce((sum, n) => sum + n, 0); // Number array logic
    } else {
        return 0; // Default case
    }
}
```

**Prefer this (specific type expectation):**
```typescript
function countStrings(data: string[]): number {
    // Good: Clear expectation of string array input
    return data.length;
}

function sumNumbers(data: number[]): number {
    // Good: Clear expectation of number array input
    return data.reduce((sum, n) => sum + n, 0);
}

// Callers handle type-specific logic:
// For strings: countStrings(myStringArray)
// For numbers: sumNumbers(myNumberArray)
```

**TypeScript-specific benefits:**

- **Better performance**: No runtime type checking overhead
- **Enhanced IntelliSense**: IDE provides accurate autocomplete and type information

## Type Annotations for All Functions

**STRICT TYPE REQUIREMENTS** - These are hard requirements for TypeScript functions:

- **All functions MUST have explicit return type annotations**
- **All parameters MUST have explicit type annotations**
- **No relying on type inference for function signatures**
- **Use strict TypeScript configuration**

**Examples:**

**Avoid this (missing type annotations):**
```typescript
// Bad: No return type, parameter types inferred
function processUser(userData) {
    return { ...userData, processed: true };
}

// Bad: Return type inferred
function calculateTotal(items: Array<{ price: number }>) {
    return items.reduce((sum, item) => sum + item.price, 0);
}
```

**Prefer this (explicit type annotations):**
```typescript
interface UserData {
    name: string;
    email: string;
}

interface ProcessedUserData extends UserData {
    processed: boolean;
}

// Good: All types explicit
function markAsProcessed(userData: UserData): ProcessedUserData {
    return { ...userData, processed: true };
}

// Good: Explicit return type
function calculateTotal(items: Array<{ price: number }>): number {
    return items.reduce((sum, item) => sum + item.price, 0);
}
```

**Benefits:**

- **Clear contracts**: Function signature documents exactly what it expects and returns
- **Better error detection**: TypeScript catches type mismatches at compile time
- **Enhanced tooling**: IDEs provide better autocomplete and refactoring support
- **Self-documenting**: Types serve as inline documentation
- **Prevents breaking changes**: Explicit return types prevent accidental signature changes

## Return New Values Instead of Modifying Arguments

**Rule & rationale:** [Return New Values Instead of Modifying Arguments](../../principles/function_design.md#return-new-values-instead-of-modifying-arguments).

**TypeScript detection:** a `void`-returning function that takes a mutable parameter is a smell worth checking — the call site often can't tell mutation from a no-op. It is sometimes a legitimate design (e.g. writing to an explicit output sink), but by default prefer returning a new value, and use `readonly` / `ReadonlyArray<T>` to make a no-mutation contract explicit in the signature.

**Avoid this (silent in-place mutation):**
```typescript
function appendSummary(records: string[], summary: string): void {
    records.push(summary); // mutates the caller's array
}

function normalizeScores(scores: number[]): void {
    for (let index = 0; index < scores.length; index++) {
        scores[index] /= 100; // invisible side-effect on caller's data
    }
}
```

**Prefer this (explicit return):**
```typescript
function appendSummary(records: readonly string[], summary: string): string[] {
    return [...records, summary];
}

function normalizeScores(scores: readonly number[]): number[] {
    return scores.map((score) => score / 100);
}
```

## Function Composition and Orchestration

**Rule, orchestrator-vs-utility model & rationale:** [Function Composition and Orchestration](../../principles/function_design.md#function-composition-and-orchestration).

The TypeScript examples below illustrate flat orchestration, API-style modules, and the orchestration-vs-utility distinction.

### Avoid Deep Call Chains

**Avoid this (deep call chain - hard to trace):**
```typescript
function processUserData(users: User[]): string {
    return formatResults(users);  // What happens? Must open file
}

function formatResults(users: User[]): string {
    return transformUsers(users);  // What happens? Must open file
}

function transformUsers(users: User[]): string {
    return filterActiveUsers(users);  // What happens? Must open file
}

function filterActiveUsers(users: User[]): string {
    return users.filter(u => u.isActive).join(',');  // Finally, actual logic!
}
```

**Prefer this (flat orchestration - clear flow):**
```typescript
import { filterActiveUsers } from './userFiltering.js';
import { applyUserTransforms } from './userTransformation.js';
import { formatAsJson } from './outputFormatting.js';

function buildPermissionMap(users: User[]): string {
    // Explicit orchestration - clear data flow
    const activeUsers = filterActiveUsers(users);
    const transformedUsers = applyUserTransforms(activeUsers);
    const formattedResults = formatAsJson(transformedUsers);
    return formattedResults;
}
```

### API-Style Module Design

Think of your modules like `lodash` or Node's built-in modules — each function independently useful.

**Good API-style module (like lodash):**
```typescript
// stringFormatting.ts - Each function is independently useful
export function capitalizeWords(text: string): string {
    return text.split(' ').map(word =>
        word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
}

export function removeExtraWhitespace(text: string): string {
    return text.split(/\s+/).join(' ').trim();
}

export function truncateWithEllipsis(text: string, maxLength: number): string {
    if (text.length <= maxLength) {
        return text;
    }
    return text.slice(0, maxLength - 3) + '...';
}
```

Each function performs actual work. You can call any of them directly.

**Bad chain-heavy module:**
```typescript
// stringFormatting.ts - Functions just call each other
export function formatText(text: string): string {
    return finalizeText(text);  // Just delegates
}

function finalizeText(text: string): string {
    return applyFormatting(text);  // Just delegates
}

function applyFormatting(text: string): string {
    return text.toUpperCase();  // Finally does something
}
```

### Orchestration vs. Utility Functions

**Good balance:**
```typescript
// utilities.ts - API-style utilities
export function calculateAverage(numbers: number[]): number {
    return numbers.reduce((sum, n) => sum + n, 0) / numbers.length;
}

export function filterPositive(numbers: number[]): number[] {
    return numbers.filter(n => n > 0);
}

export function roundToDecimals(value: number, decimals: number): number {
    const factor = Math.pow(10, decimals);
    return Math.round(value * factor) / factor;
}

// orchestration.ts - Compose utilities
import { calculateAverage, filterPositive, roundToDecimals } from './utilities.js';

export function analyzeData(numbers: number[]): number {
    // Orchestration with explicit data flow
    const positiveNumbers = filterPositive(numbers);
    const averageValue = calculateAverage(positiveNumbers);
    const roundedResult = roundToDecimals(averageValue, 2);
    return roundedResult;
}
```

**Bad: All orchestration, no utilities:**
```typescript
function analyzeData(numbers: number[]): number {
    return roundResult(numbers);
}

function roundResult(numbers: number[]): number {
    return calculateAndRound(numbers);
}

function calculateAndRound(numbers: number[]): number {
    const positive = numbers.filter(n => n > 0);
    const average = positive.reduce((sum, n) => sum + n, 0) / positive.length;
    return Math.round(average * 100) / 100;
}
```

**TypeScript-specific benefit:** flat composition gives TypeScript more accurate type inference across the pipeline.