# Testing and Quality Guidelines

This document covers TypeScript-specific testing practices (vitest), code quality tools, and automated enforcement. The language-agnostic testing principles live in [Testing Principles](../../principles/testing.md); this page adds concrete examples and TypeScript-specific tooling.

## Testing Objectives

See [Testing Objectives](../../principles/testing.md#testing-objectives) for why we test.

## Executable Specifications

[Specification SSoT](../../principles/specification_ssot.md) asks for a
specification in a form that runs, and ranks those forms by how much they
cover. Two of its rungs are available in TypeScript: the type system carries
constraints that make illegal states unrepresentable, and a property framework
states a law over a domain.

One is not. That document's strongest code-reading rung — a contract checked
by a search for a counterexample over the function's execution paths — has no
instrument prescribed here for TypeScript. That is a gap in tooling, not
a licence to specify a unit in prose: use the strongest rung that does have an
instrument.

## Testing Strategy for Small Functions

See [Testing Strategy for Small Functions](../../principles/testing.md#testing-strategy-for-small-functions) for the tiered approach, the "Is it a public API?" decision tree, and the rationale.

The examples below show the strategy applied in TypeScript.

### Tier 1: Public APIs (MUST Test Directly)

```typescript
// Public API - MUST test directly
export function registerUser(email: string, password: string): Promise<RegistrationResult> {
    /** Main entry point for user registration. */
    const validatedEmail = validateEmailFormat(email);
    const hashedPassword = hashPassword(password);
    return saveUserToDatabase(validatedEmail, hashedPassword);
}
```

### Tier 2: Private Helpers (Pragmatic Approach)

```typescript
// Private helper - test indirectly through registerUser
function validateEmailFormat(email: string): string {
    /** Simple formatting - covered by public API test. */
    return email.toLowerCase().trim();
}
```

```typescript
// Private helper - test DIRECTLY (critical security logic!)
function hashPassword(password: string): Promise<string> {
    /** Password hashing is security-critical - needs direct tests. */
    if (password.length < 8) {
        throw new Error("Password must be at least 8 characters");
    }
    return bcrypt.hash(password, 12);
}
```

### Tier 3: Use Coverage to Verify

<!-- not executed: shell commands -->
<!-- pytest.mark.skip -->
```bash
# Run tests with coverage
npm run test:coverage

# View HTML coverage report
open coverage/index.html
```

### Example: Complete Module Testing

```typescript
// module: userService.ts

export async function registerUser(email: string, password: string): Promise<UserRegistrationResult> {
    /** Public API - test directly. */
    const validatedEmail = validateAndNormalizeEmail(email);
    const hashedPassword = await hashPasswordSecurely(password);
    const userId = generateUserId();
    return saveUser(userId, validatedEmail, hashedPassword);
}

function validateAndNormalizeEmail(email: string): string {
    /** Private - has edge cases, test directly. */
    const normalized = email.toLowerCase().trim();
    if (!normalized.includes("@") || !normalized.split("@")[1].includes(".")) {
        throw new Error("Invalid email format");
    }
    return normalized;
}

async function hashPasswordSecurely(password: string): Promise<string> {
    /** Private - critical security, test directly. */
    if (password.length < 8) {
        throw new Error("Password too short");
    }
    return bcrypt.hash(password, 12);
}

function generateUserId(): string {
    /** Private - simple, test indirectly. */
    return crypto.randomUUID();
}

async function saveUser(userId: string, email: string, password: string): Promise<UserRegistrationResult> {
    /** Private - simple, test indirectly. */
    return { id: userId, email };
}
```

```typescript
// test: userService.test.ts

describe('registerUser', () => {
    /** Test public API - Tier 1. */

    it('should register user with valid inputs', async () => {
        /** Test successful registration. */
        const result = await registerUser("test@example.com", "password123");
        expect(result.email).toBe("test@example.com");
        expect(result.id).toBeDefined();
    });
});

describe('validateAndNormalizeEmail', () => {
    /** Test private helper directly - has edge cases (Tier 2). */

    it('should normalize email to lowercase', () => {
        /** Test email normalization. */
        const result = validateAndNormalizeEmail("TEST@EXAMPLE.COM");
        expect(result).toBe("test@example.com");
    });

    it('should reject invalid email format', () => {
        /** Test email validation. */
        expect(() => validateAndNormalizeEmail("notanemail")).toThrow("Invalid email format");
    });
});

describe('hashPasswordSecurely', () => {
    /** Test private helper directly - critical security (Tier 2). */

    it('should reject short passwords', async () => {
        /** Test password length validation. */
        await expect(hashPasswordSecurely("short")).rejects.toThrow("Password too short");
    });

    it('should return bcrypt hash', async () => {
        /** Test password hashing. */
        const result = await hashPasswordSecurely("password123");
        expect(typeof result).toBe('string');
        expect(result.length).toBeGreaterThan(20);
    });
});

// generateUserId and saveUser tested indirectly through registerUser
```

## Unit Testing Requirements

**MANDATORY TESTING STANDARDS** - All code must meet these testing requirements:

- **All public APIs**: MUST have comprehensive test coverage (Tier 1)
- **Critical business logic**: MUST have direct tests (Tier 2)
- **Complex private functions**: MUST be tested based on tiered approach (Tier 2)
- **Type guards and validators**: MUST have comprehensive test coverage
- **Error paths**: MUST be tested explicitly

**Enforcement Rules:**

- **Any public API without tests is a violation** that must be addressed before merging
- **Test coverage must meet the overall threshold** set in the coverage tool's configuration
- **All error conditions must be tested** explicitly
- **No shipping code without passing tests**

### Testing Patterns

Structure tests using the [Arrange-Act-Assert pattern](../../principles/testing.md#test-structure-aaa-pattern), follow the [test naming conventions](../../principles/testing.md#test-naming-conventions), and keep tests [isolated and independent](../../principles/testing.md#test-isolation-and-independence).

**Test Structure:**
```typescript
// userProcessor.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { processUser, validateUserData } from './userProcessor.js';

describe('processUser', () => {
    const validUserData = {
        name: 'John Doe',
        email: 'john@example.com',
        age: 30
    };

    it('should process valid user data successfully', () => {
        const result = processUser(validUserData);

        expect(result).toEqual({
            ...validUserData,
            processed: true,
            timestamp: expect.any(String)
        });
    });

    it('should throw error for invalid user data', () => {
        const invalidData = { name: '', email: 'invalid' };

        expect(() => processUser(invalidData)).toThrow('Invalid user data');
    });

    it('should handle missing optional fields', () => {
        const dataWithoutAge = {
            name: 'Jane Doe',
            email: 'jane@example.com'
        };

        const result = processUser(dataWithoutAge);

        expect(result.age).toBeUndefined();
        expect(result.processed).toBe(true);
    });
});

describe('validateUserData', () => {
    it('should return true for valid user data', () => {
        const validData = {
            name: 'John Doe',
            email: 'john@example.com'
        };

        expect(validateUserData(validData)).toBe(true);
    });

    it('should return false for missing name', () => {
        const invalidData = {
            name: '',
            email: 'john@example.com'
        };

        expect(validateUserData(invalidData)).toBe(false);
    });

    it('should return false for invalid email', () => {
        const invalidData = {
            name: 'John Doe',
            email: 'invalid-email'
        };

        expect(validateUserData(invalidData)).toBe(false);
    });
});
```

**Testing Async Functions:**

Mock external dependencies (see [Mocking External Dependencies](../../principles/testing.md#mocking-external-dependencies)) so tests stay deterministic:

```typescript
// asyncProcessor.test.ts
import { describe, it, expect, vi } from 'vitest';
import { fetchUserData, saveUserData } from './asyncProcessor.js';

describe('fetchUserData', () => {
    it('should return user data on successful fetch', async () => {
        // Mock fetch globally
        global.fetch = vi.fn().mockResolvedValue({
            ok: true,
            json: () => Promise.resolve({ id: '1', name: 'John' })
        });

        const result = await fetchUserData('1');

        expect(result.success).toBe(true);
        if (result.success) {
            expect(result.data.name).toBe('John');
        }
    });

    it('should return error on fetch failure', async () => {
        global.fetch = vi.fn().mockResolvedValue({
            ok: false,
            status: 404,
            statusText: 'Not Found'
        });

        const result = await fetchUserData('999');

        expect(result.success).toBe(false);
        if (!result.success) {
            expect(result.error.type).toBe('network');
            expect(result.error.status).toBe(404);
        }
    });

    it('should handle network errors', async () => {
        global.fetch = vi.fn().mockRejectedValue(new Error('Network error'));

        const result = await fetchUserData('1');

        expect(result.success).toBe(false);
        if (!result.success) {
            expect(result.error.message).toBe('Network error');
        }
    });
});
```

## Type Testing Patterns

**TYPE-LEVEL TESTING** - Ensure type correctness with TypeScript testing:

```typescript
// types.test.ts
import { expectType, expectError, expectAssignable } from 'tsd';
import { processUser, validateUserData } from './userProcessor.js';
import type { UserData, ProcessedUserData } from './types.js';

// ✅ Test function return types
const userData: UserData = {
    name: 'John',
    email: 'john@example.com'
};

const processed = processUser(userData);
expectType<ProcessedUserData>(processed);

// ✅ Test type constraints
expectAssignable<UserData>({
    name: 'John',
    email: 'john@example.com',
    age: 30
});

// ✅ Test type errors
expectError<UserData>({
    name: 'John'
    // Missing email should cause type error
});

expectError(processUser({
    name: 123,  // Wrong type should cause error
    email: 'john@example.com'
}));

// ✅ Test generic constraints
import { pick } from './utils.js';

const user = { id: '1', name: 'John', email: 'john@example.com' };
const picked = pick(user, ['name', 'email']);

expectType<{ name: string; email: string }>(picked);

// This should cause a type error
expectError(pick(user, ['name', 'invalidProperty']));
```

**Testing Type Guards:**
```typescript
// typeGuards.test.ts
import { describe, it, expect } from 'vitest';
import { isUser, isUserArray } from './typeGuards.js';

describe('isUser', () => {
    it('should return true for valid user object', () => {
        const validUser = {
            id: '1',
            name: 'John',
            email: 'john@example.com'
        };

        expect(isUser(validUser)).toBe(true);

        // TypeScript type narrowing test
        if (isUser(validUser)) {
            // These should not cause TypeScript errors
            expect(validUser.id).toBe('1');
            expect(validUser.name).toBe('John');
            expect(validUser.email).toBe('john@example.com');
        }
    });

    it('should return false for invalid objects', () => {
        expect(isUser(null)).toBe(false);
        expect(isUser(undefined)).toBe(false);
        expect(isUser({})).toBe(false);
        expect(isUser({ id: '1' })).toBe(false);
        expect(isUser({ id: 123, name: 'John', email: 'john@example.com' })).toBe(false);
    });
});
```

## Coverage Requirements

See [Coverage Requirements](../../principles/testing.md#coverage-requirements) for what coverage must reach. Measure coverage with `npm run test:coverage`, and enforce the overall threshold in CI (see [Automated Enforcement](#automated-enforcement)).

## Code Quality Tools Configuration

**ESLINT CONFIGURATION** - Comprehensive ESLint setup for TypeScript. ESLint
reads a flat config named `eslint.config.js`, so the configuration is a
JavaScript module rather than JSON. It requires `eslint`, `@eslint/js`,
`typescript-eslint` and `eslint-plugin-import-x`, and it is an ES module, so
`package.json` must declare `"type": "module"`:

```javascript
// eslint.config.js
import eslint from '@eslint/js';
import tseslint from 'typescript-eslint';
import importX from 'eslint-plugin-import-x';

export default tseslint.config(
    eslint.configs.recommended,
    tseslint.configs.recommendedTypeChecked,
    {
        files: ['**/*.{ts,tsx}'],
        languageOptions: {
            parserOptions: {
                project: ['./tsconfig.json'],
                tsconfigRootDir: import.meta.dirname
            }
        },
        plugins: { 'import-x': importX },
        rules: {
            // Enforce strict guidelines
            '@typescript-eslint/explicit-function-return-type': 'error',
            '@typescript-eslint/no-explicit-any': 'error',
            '@typescript-eslint/no-unused-vars': 'error',
            'prefer-const': 'error',
            '@typescript-eslint/no-require-imports': 'error',

            // max equals the parameter_limit of SMELL-H1
            'max-params': ['error', { max: 5 }],

            // Naming conventions
            '@typescript-eslint/naming-convention': [
                'error',
                {
                    selector: 'variableLike',
                    format: ['camelCase'],
                    leadingUnderscore: 'forbid',
                    trailingUnderscore: 'forbid'
                },
                {
                    selector: 'function',
                    format: ['camelCase'],
                    leadingUnderscore: 'forbid'
                },
                {
                    selector: 'typeLike',
                    format: ['PascalCase']
                }
            ],

            // Import/export
            'import-x/no-default-export': 'error',

            // TypeScript specific
            '@typescript-eslint/array-type': ['error', { default: 'array-simple' }],
            '@typescript-eslint/consistent-type-imports': 'error',
            '@typescript-eslint/consistent-type-definitions': ['error', 'interface'],

            // Prevent common errors
            '@typescript-eslint/no-floating-promises': 'error',
            '@typescript-eslint/await-thenable': 'error',
            '@typescript-eslint/require-await': 'error'
        }
    }
);
```

`max-params` must equal the `parameter_limit` that [`rules/typescript.json`](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/rules/typescript.json) sets for SMELL-H1.

Three rule names are bound to the package that provides them, so they change
when the package does:

- `prefer-const` is the core rule. `@typescript-eslint` provides no copy of it.
- `@typescript-eslint/no-require-imports` is the name of the rule that forbids
  `require` in TypeScript.
- `import-x/no-default-export` enforces
  [named exports over default exports](module_organization.md#use-es-modules-only).
  `eslint-plugin-import-x` supplies it; `eslint-plugin-import` declares no peer
  support for ESLint 10.

**PRETTIER CONFIGURATION** - Consistent formatting:

```json
// .prettierrc.json
{
    "semi": true,
    "trailingComma": "es5",
    "singleQuote": true,
    "printWidth": 120,
    "tabWidth": 4,
    "useTabs": false,
    "bracketSpacing": true,
    "arrowParens": "avoid"
}
```

**TYPESCRIPT CONFIGURATION** - Strict compiler settings:

```json
// tsconfig.json
{
    "compilerOptions": {
        "target": "ES2022",
        "module": "ESNext",
        "moduleResolution": "bundler",
        "allowImportingTsExtensions": true,
        "noEmit": true,

        // Strict type checking
        "strict": true,
        "noUnusedLocals": true,
        "noUnusedParameters": true,
        "exactOptionalPropertyTypes": true,
        "noImplicitReturns": true,
        "noFallthroughCasesInSwitch": true,
        "noUncheckedIndexedAccess": true,
        "allowUnusedLabels": false,
        "allowUnreachableCode": false,
        "noImplicitOverride": true,
        "noPropertyAccessFromIndexSignature": true,

        // Module resolution
        "esModuleInterop": true,
        "allowSyntheticDefaultImports": true,
        "forceConsistentCasingInFileNames": true,
        "skipLibCheck": true
    },
    "include": ["src/**/*"],
    "exclude": ["node_modules", "dist", "**/*.test.ts"]
}
```

## Automated Enforcement

**PRE-COMMIT HOOKS** - Automated quality checks before commits:

```json
// package.json
{
    "type": "module",
    "scripts": {
        "lint": "eslint src",
        "lint:fix": "eslint src --fix",
        "type-check": "tsc --noEmit",
        "format": "prettier --write src/**/*.{ts,tsx}",
        "format:check": "prettier --check src/**/*.{ts,tsx}",
        "test": "vitest run",
        "test:watch": "vitest",
        "test:coverage": "vitest run --coverage",
        "quality:check": "npm run lint && npm run type-check && npm run format:check && npm run test"
    },
    "husky": {
        "hooks": {
            "pre-commit": "lint-staged",
            "commit-msg": "commitlint -E HUSKY_GIT_PARAMS"
        }
    },
    "lint-staged": {
        "*.{ts,tsx}": [
            "eslint --fix",
            "prettier --write",
            "git add"
        ]
    }
}
```

**CI/CD PIPELINE** - Automated checks in continuous integration:

```yaml
# .github/workflows/quality.yml
name: Code Quality

on: [push, pull_request]

jobs:
    quality:
        runs-on: ubuntu-latest

        steps:
            - uses: actions/checkout@v3

            - name: Setup Node.js
              uses: actions/setup-node@v3
              with:
                  node-version: '22'
                  cache: 'npm'

            - name: Install dependencies
              run: npm ci

            - name: Type checking
              run: npm run type-check

            - name: Linting
              run: npm run lint

            - name: Format checking
              run: npm run format:check

            - name: Run tests
              run: npm run test:coverage

            - name: Check coverage thresholds
              run: |
                  # Fail if coverage is below 80%
                  npm run test:coverage -- --reporter=json --outputFile=coverage.json
                  node -e "
                    const coverage = require('./coverage.json');
                    const threshold = 80;
                    const actual = coverage.total.lines.pct;
                    if (actual < threshold) {
                      console.error(\`Coverage \${actual}% is below threshold \${threshold}%\`);
                      process.exit(1);
                    }
                  "
```

## Quality Gates

**MERGE REQUIREMENTS** - All pull requests must pass these gates:

1. **All TypeScript compiler checks pass** (zero errors)
2. **All ESLint rules pass** (zero warnings/errors)
3. **Code formatting is consistent** (Prettier)
4. **Test coverage meets the overall threshold** (the coverage check in CI)
5. **All tests pass** (zero failures)
6. **No function body exceeds the limit of [SMELL-C1](../../smells/SMELL-C1.md)** (checked in review — see [What Counts as One Statement](function_design.md#what-counts-as-one-statement))
7. **No circular dependencies** (automated check)

**Enforcement Script:**
```typescript
// scripts/qualityGate.ts
async function runQualityGate(): Promise<void> {
    const checks = [
        { name: 'TypeScript compilation', command: 'npm run type-check' },
        { name: 'ESLint', command: 'npm run lint' },
        { name: 'Prettier', command: 'npm run format:check' },
        { name: 'Tests', command: 'npm run test' },
        { name: 'Coverage', command: 'npm run test:coverage' }
    ];

    let allPassed = true;

    for (const check of checks) {
        try {
            console.log(`Running ${check.name}...`);
            execSync(check.command, { stdio: 'inherit' });
            console.log(`✅ ${check.name} passed`);
        } catch (error) {
            console.error(`❌ ${check.name} failed`);
            allPassed = false;
        }
    }

    if (!allPassed) {
        console.error('\nQuality gate failed. Please fix the issues above.');
        process.exit(1);
    }

    console.log('\n✅ All quality checks passed!');
}

runQualityGate().catch(console.error);
```

**Benefits of Automated Quality:**

- **Consistent standards**: Automated enforcement prevents degradation
- **Early detection**: Issues caught before code review
- **Reduced review time**: Focus on logic rather than style
- **Measurable quality**: Track improvements over time
- **Team alignment**: Shared standards across all developers
