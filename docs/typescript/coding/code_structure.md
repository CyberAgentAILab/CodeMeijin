# Code Structure Guidelines

This document covers best practices for structuring code, managing complexity, and designing classes effectively in TypeScript.

## Constant Configuration vs. Artificial Grouping

For the critical distinction between constant configuration and artificial grouping, and the flexibility principle behind it, see [Constant Configuration vs. Artificial Grouping](../../principles/code_structure.md#constant-configuration-vs-artificial-grouping).

TypeScript examples of constant configuration: `this.apiEndpoint`, `this.delimiter`, `this.defaultTimeout`, set once in the constructor and never modified. In TypeScript, avoid creating config *interfaces* for values that aren't truly constant.

## When to Use Classes

For the class usage criteria, decision framework, and why member-variable communication is an anti-pattern, see [When to Use Classes](../../principles/code_structure.md#when-to-use-classes). TypeScript examples follow. In TypeScript, member variables that hold constant configuration should be declared `readonly`.

**Avoid this (member variable communication):**
```typescript
class BadProcessor {
    private tempData: string | null = null;  // Bad: temporary storage
    private result: string | null = null;    // Bad: communication between methods

    loadData(filename: string): void {
        // Bad: storing in member variable for other methods
        const fs = require('fs');
        this.tempData = fs.readFileSync(filename, 'utf8');
    }

    processData(): void {
        // Bad: depends on member variable set by another method
        if (this.tempData === null) {
            throw new Error("Must call loadData first!");
        }
        this.result = this.tempData.toUpperCase();
    }

    getResult(): string {
        // Bad: another hidden dependency
        if (this.result === null) {
            throw new Error("Must call processData first!");
        }
        return this.result;
    }
}
```

**Prefer this (explicit argument passing):**
```typescript
function loadData(filename: string): string {
    const fs = require('fs');
    return fs.readFileSync(filename, 'utf8');
}

function uppercaseContent(rawData: string): string {
    return rawData.toUpperCase();
}

function loadAndUppercase(filename: string): string {
    const rawData = loadData(filename);
    return uppercaseContent(rawData);
}
```

TypeScript-specific harm of the anti-pattern: nullable member state is harder to track through the type system.

**Good class usage (shared constants):**
```typescript
class HttpClient {
    constructor(
        private readonly baseUrl: string,  // Constant configuration
        private readonly timeout: number   // Constant configuration
    ) {}

    get(path: string): Promise<Response> {
        // Uses this.baseUrl and this.timeout constants
        return fetch(this.baseUrl + path, { signal: AbortSignal.timeout(this.timeout) });
    }

    post(path: string, body: object): Promise<Response> {
        // Uses this.baseUrl and this.timeout constants
        return fetch(this.baseUrl + path, {
            method: 'POST',
            body: JSON.stringify(body),
            signal: AbortSignal.timeout(this.timeout),
        });
    }
}
```

**Avoid this (no shared constants):**
```typescript
class DataUtils {  // Bad: just grouping unrelated functions
    calculateAverage(data: number[]): number {
        return data.reduce((sum, n) => sum + n, 0) / data.length;
    }

    formatText(text: string): string {
        return text.trim().toUpperCase();
    }
}
```

**Prefer this (separate functions):**
```typescript
function calculateAverage(data: number[]): number {
    return data.reduce((sum, n) => sum + n, 0) / data.length;
}

function formatText(text: string): string {
    return text.trim().toUpperCase();
}
```

## Interface Segregation Principle

**INTERFACE DESIGN RULES** - Keep interfaces focused and cohesive:

- **Interfaces should be small and focused** on a single responsibility
- **Never force classes to implement methods they don't need**
- **Split large interfaces into smaller, specific ones**
- **Use composition to combine multiple interfaces when needed**

**Examples:**

**Avoid this (fat interface):**
```typescript
interface UserManager {
    // Authentication methods
    login(username: string, password: string): boolean;
    logout(userId: string): void;

    // Profile management
    updateProfile(userId: string, profile: UserProfile): void;
    getProfile(userId: string): UserProfile;

    // Admin methods
    deleteUser(userId: string): void;
    listAllUsers(): UserProfile[];

    // Notification methods
    sendEmail(userId: string, message: string): void;
    sendSms(userId: string, message: string): void;
}
```

**Prefer this (segregated interfaces):**
```typescript
interface Authenticator {
    login(username: string, password: string): boolean;
    logout(userId: string): void;
}

interface ProfileManager {
    updateProfile(userId: string, profile: UserProfile): void;
    getProfile(userId: string): UserProfile;
}

interface UserAdministrator {
    deleteUser(userId: string): void;
    listAllUsers(): UserProfile[];
}

interface NotificationSender {
    sendEmail(userId: string, message: string): void;
    sendSms(userId: string, message: string): void;
}

// Compose interfaces when needed
class UserService implements Authenticator, ProfileManager {
    login(username: string, password: string): boolean {
        // Implementation
        return true;
    }

    logout(userId: string): void {
        // Implementation
    }

    updateProfile(userId: string, profile: UserProfile): void {
        // Implementation
    }

    getProfile(userId: string): UserProfile {
        // Implementation
        return {} as UserProfile;
    }
}
```

**Benefits:**

- **Easier testing**: Mock only the interfaces you need
- **Better flexibility**: Classes implement only relevant interfaces
- **Clearer dependencies**: Explicit about what functionality is required
- **Easier refactoring**: Changes to one interface don't affect others
- **Better separation of concerns**: Each interface has a single responsibility

## Composition Over Inheritance

**AVOID DEEP INHERITANCE HIERARCHIES** - Prefer composition and interfaces:

- **Maximum inheritance depth**: the limit of [SMELL-H5](../../smells/SMELL-H5.md)
- **Use composition and interfaces** instead of complex inheritance trees
- **Favor dependency injection** over inheritance for shared behavior
- **Keep inheritance relationships simple and obvious**

**Examples:**

**Avoid this (deep inheritance):**
```typescript
class Animal {
    move(): void { console.log('Moving'); }
}

class Mammal extends Animal {
    breathe(): void { console.log('Breathing'); }
}

class Primate extends Mammal {
    climb(): void { console.log('Climbing'); }
}

class Human extends Primate {  // 4 levels deep!
    speak(): void { console.log('Speaking'); }
}
```

**Prefer this (composition with interfaces):**
```typescript
interface Movable {
    move(): void;
}

interface Breathable {
    breathe(): void;
}

interface Climbable {
    climb(): void;
}

interface Speakable {
    speak(): void;
}

class Human implements Movable, Breathable, Climbable, Speakable {
    move(): void { console.log('Moving'); }
    breathe(): void { console.log('Breathing'); }
    climb(): void { console.log('Climbing'); }
    speak(): void { console.log('Speaking'); }
}

// Or use composition
class Human {
    constructor(
        private readonly movement: Movable,
        private readonly breathing: Breathable,
        private readonly climbing: Climbable,
        private readonly speech: Speakable
    ) {}

    move(): void { this.movement.move(); }
    breathe(): void { this.breathing.breathe(); }
    climb(): void { this.climbing.climb(); }
    speak(): void { this.speech.speak(); }
}
```

**Benefits of composition:**

- **More flexible**: Can change behavior at runtime
- **Easier testing**: Mock individual components
- **Clearer dependencies**: Explicit about what's needed
- **No inheritance complexities**: Avoid issues like diamond problem
- **Better type safety**: TypeScript handles composition better than deep inheritance

## Module Boundaries

For when to draw a module boundary and the rules that keep it changeable (minimal stable interface, explicit data flow, one-directional dependencies), see [Module Boundaries](../../principles/code_structure.md#module-boundaries). TypeScript specifics follow.

**Hiding internals — omit `export`.** In TypeScript the module boundary is the file: an exported binding is public, an unexported one is unreachable from outside. Callers depend only on what a file exports, so unexported helpers stay free to change. For a directory-level module, re-export the public surface from an `index.ts` barrel and let callers import the directory, never its internal files.

```typescript
// trialParsing.ts — public interface: parseTrialRows; the rest are file-private
interface TrialRow {
    accuracy: number;
    latencyMs: number;
}

function splitCsvLine(line: string): string[] {
    return line.replace(/\n$/, "").split(",");
}

function parseTrialRow(fields: string[]): TrialRow {
    return { accuracy: Number(fields[0]), latencyMs: Number(fields[1]) };
}

export function parseTrialRows(lines: string[]): TrialRow[] {
    return lines.map((line) => parseTrialRow(splitCsvLine(line)));
}
```

`splitCsvLine` and `parseTrialRow` are never exported, so no code outside this file can couple to them; only `parseTrialRows` is part of the interface. When a module is a class, use `#private` fields for the same effect — internals the type system forbids callers from touching.

**Example (a CSV metrics workshop split into three modules):**

```
trialParsing.ts     — parseTrialRows (exported); splitCsvLine, parseTrialRow (file-private)
trialStatistics.ts  — computeMean, computeStandardDeviation, computeMin, computeMax
main.ts             — orchestrates parsing → statistics with explicit data flow
```

The dependency runs one way — `main.ts` imports the other two, and they import nothing from each other — so either can be tested or replaced on its own, and a change to the statistics module never touches the parser.

## Inline Comments

For the rule (write *why*, not *what*/*how*), the deletion test, and what belongs in a comment, see [Inline Comments](../../principles/code_structure.md#inline-comments). TypeScript examples follow.

**Avoid this (What/How — code narration):**

```typescript
interface User { isActive: boolean; score: number; }

function processUserData(user: User): number | null {
    // check if user is active
    if (!user.isActive) {
        return null;
    }

    // multiply score by 1.5 to calculate bonus
    const bonusScore = user.score * 1.5;

    // return minimum of bonusScore and 100
    return Math.min(bonusScore, 100);
}
```

**Prefer this (Why — non-obvious reasoning only):**

```typescript
interface User { isActive: boolean; score: number; }

function calculateLoyaltyBonus(user: User): number | null {
    if (!user.isActive) {
        return null;
    }

    // 2025-Q1 marketing requirement: retained users receive a 50% score bonus,
    // capped at 100 per the scoring system's maximum value spec
    return Math.min(user.score * 1.5, 100);
}
```

If you cannot write the *why* without just restating the code, delete the comment entirely.
