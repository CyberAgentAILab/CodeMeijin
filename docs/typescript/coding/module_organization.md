# Module Organization Guidelines

This document covers best practices for organizing code into modules, managing dependencies, and creating maintainable project structures in TypeScript.

## Avoid Hardcoding Environment-Dependent Values

The rule, rationale, and benefits are language-agnostic: see [Avoid Hardcoding Environment-Dependent Values](../../principles/module_organization.md#avoid-hardcoding-environment-dependent-values). TypeScript-specific examples follow.

**Avoid this (hardcoded environment-dependent values):**
```typescript
function loadData(): string {
    // Bad: Hardcoded absolute path specific to one machine
    const fs = require('fs');
    return fs.readFileSync('/Users/john/Documents/data.csv', 'utf8');
}

async function connectToApi(): Promise<Response> {
    // Bad: Hardcoded URL and credentials
    const apiUrl = "http://localhost:3000/api";
    const apiKey = "abc123secretkey";
    return fetch(`${apiUrl}/data`, {
        headers: { "Authorization": `Bearer ${apiKey}` }
    });
}

function saveResults(data: string): void {
    // Bad: Hardcoded Windows-specific path
    const outputPath = "C:\\Users\\john\\results\\output.txt";
    const fs = require('fs');
    fs.writeFileSync(outputPath, data);
}
```

**Prefer this (configurable environment values):**
```typescript
function loadData(filePath: string): string {
    // Good: File path passed as parameter
    const fs = require('fs');
    return fs.readFileSync(filePath, 'utf8');
}

async function connectToApi(apiUrl: string, apiKey: string): Promise<Response> {
    // Good: Configuration passed as parameters
    return fetch(`${apiUrl}/data`, {
        headers: { "Authorization": `Bearer ${apiKey}` }
    });
}

function saveResults(data: string, outputDirectory: string): void {
    // Good: Output directory configurable
    const path = require('path');
    const fs = require('fs');
    const outputPath = path.join(outputDirectory, 'output.txt');
    fs.writeFileSync(outputPath, data);
}

// Usage with configuration
interface AppConfig {
    dataFile: string;
    apiUrl: string;
    apiKey: string;
    outputDir: string;
}

function getApiUrl(): string {
    const url = process.env.API_URL;
    if (!url) throw new Error('API_URL environment variable is required');
    return url;
}

function getApiKey(): string {
    const key = process.env.API_KEY;
    if (!key) throw new Error('API_KEY environment variable is required');
    return key;
}

async function main(): Promise<void> {
    const config: AppConfig = {
        dataFile: "data/input.csv",
        apiUrl: getApiUrl(),
        apiKey: getApiKey(),
        outputDir: "results"
    };
    const data = loadData(config.dataFile);
    const apiResponse = await connectToApi(config.apiUrl, config.apiKey);
    saveResults(apiResponse, config.outputDir);
}

main().catch(console.error);
```

**Better alternatives for environment-dependent values:**

1. **Configuration files:**
```typescript
// config.json
{
    "dataFile": "data/input.csv",
    "apiUrl": "https://api.example.com",
    "outputDirectory": "results"
}

// Code
function loadConfig(configPath: string): AppConfig {
    const fs = require('fs');
    const configData = fs.readFileSync(configPath, 'utf8');
    return JSON.parse(configData);
}
```

2. **Environment variables:**
```typescript
function getDatabaseUrl(): string {
    const url = process.env.DATABASE_URL;
    if (!url) throw new Error('DATABASE_URL environment variable is required');
    return url;
}

function getApiEndpoint(): string {
    const endpoint = process.env.API_ENDPOINT;
    if (!endpoint) throw new Error('API_ENDPOINT environment variable is required');
    return endpoint;
}

function getPort(): number {
    const port = parseInt(process.env.PORT || "3000", 10);
    if (isNaN(port)) throw new Error('PORT must be a valid integer');
    return port;
}
```

3. **Relative paths:**
```typescript
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

function getDataDirectory(): string {
    // Good: Relative to current working directory
    return join(process.cwd(), 'data');
}

function getConfigFile(): string {
    // Good: Relative to module location
    const __filename = fileURLToPath(import.meta.url);
    const __dirname = dirname(__filename);
    return join(__dirname, 'config.json');
}
```

## Configuration Validation: Required vs. Optional

**FAIL-FAST PHILOSOPHY** - Distinguish between required configuration (must fail-fast) and optional tuning (safe defaults allowed).

### The Decision Framework

When reading configuration from environment variables or files, ask:

1. **"If this value is wrong, will the failure be silent or confusing?"**
   - Silent/confusing failure → **FAIL-FAST** ✅
   - Immediate obvious error → Defaults may be OK

2. **"Is there ONE universally correct value for ALL environments?"**
   - No (varies by environment/deployment) → **FAIL-FAST** ✅
   - Yes (same value everywhere) → Defaults OK

3. **"What happens if this value is wrong?"**
   - Wrong system/behavior/data corruption → **FAIL-FAST** ✅
   - Suboptimal performance/UX → Defaults OK

**When in doubt: FAIL-FAST**

### Required Configuration (Fail-Fast)

Configuration that affects **correctness, security, or data integrity**:

- ✅ **API endpoints/URLs** - Wrong URL connects to wrong system (silent failure)
- ✅ **Database connection strings** - Wrong DB causes data corruption/isolation breach
- ✅ **Authentication credentials** - Security critical
- ✅ **Store IDs / Tenant IDs** - Wrong ID violates data isolation
- ✅ **Service ports in multi-service architecture** - Port mismatch causes silent connection failure
- ✅ **Feature flags affecting business logic** - Wrong flag changes application behavior
- ✅ **File paths for critical operations** - Wrong path risks data loss

**Implementation: Fail-Fast Pattern**

```typescript
function getApiUrl(): string {
  const url = process.env.API_URL;
  if (!url) {
    throw new Error(
      'API_URL environment variable is required. ' +
      'Set it to your backend URL (e.g., http://192.168.1.100:8000)'
    );
  }
  return url;
}

function getDatabaseUrl(): string {
  const dbUrl = process.env.DATABASE_URL;
  if (!dbUrl) {
    throw new Error(
      'DATABASE_URL environment variable is required. ' +
      'Example: postgresql://localhost/dbname'
    );
  }
  return dbUrl;
}
```

### Optional Configuration (Defaults Allowed)

Configuration with **universally safe defaults** that only affect performance/UX:

- ✅ **Request timeouts** - Wrong value makes requests slow, not broken (e.g., 30 seconds)
- ✅ **Retry counts** - Wrong value is suboptimal, not broken (e.g., 3 attempts)
- ✅ **Log levels** - Wrong value gives too many/few logs, not broken (e.g., INFO)
- ✅ **Pagination sizes** - Wrong value affects UX, not correctness (e.g., 20 items)
- ✅ **Cache TTL** - Wrong value affects performance, not correctness (e.g., 60 seconds)
- ✅ **Connection pool sizes** - Wrong value affects performance (e.g., 10 connections)

**⚠️ Single-service port exception**: Port numbers may use defaults ONLY if:

- Single standalone service (not multi-service architecture)
- Standard port for protocol (e.g., 80 for HTTP, 443 for HTTPS)
- Development-only usage (production should be explicit)

**Implementation: Safe Defaults Pattern**

```typescript
function getRequestTimeout(): number {
  return parseInt(process.env.REQUEST_TIMEOUT || '30000', 10);
}

function getLogLevel(): string {
  return process.env.LOG_LEVEL || 'INFO';
}

function getRetryCount(): number {
  return parseInt(process.env.RETRY_COUNT || '3', 10);
}
```

### Real-World Example: Port Numbers

Port numbers demonstrate why context matters:

**❌ Bad: Silent failure risk**
```typescript
// Frontend expects backend on port 8000
const BACKEND_URL = `http://localhost:${process.env.BACKEND_PORT || '8000'}`;

// If backend actually runs on 8080, frontend silently fails
// User sees connection errors without understanding why
```

**✅ Good: Fail-fast**
```typescript
function getBackendPort(): number {
  const portStr = process.env.BACKEND_PORT;
  if (!portStr) {
    throw new Error(
      'BACKEND_PORT is required. ' +
      'Must match the port where backend is running.'
    );
  }
  return parseInt(portStr, 10);
}

const BACKEND_URL = `http://localhost:${getBackendPort()}`;
// Typo or missing value fails immediately with clear message
```

### Why This Matters: The Typo Problem

**Silent failure example:**
```typescript
// Developer typo: API_BAES_URL instead of API_BASE_URL
const apiUrl = process.env.API_BAES_URL || "http://localhost:8000";

// Application silently uses localhost instead of production server
// Causes confusing bugs that are hard to debug
```

**Fail-fast solution:**
```typescript
function getApiUrl(): string {
  const url = process.env.API_BASE_URL;
  if (!url) {
    throw new Error('API_BASE_URL environment variable is required');
  }
  return url;
}

// Typo in variable name → immediate crash with clear error
// Developer fixes typo in seconds, not hours
```

### Summary: The Core Rule

**"Configuration that affects correctness must fail-fast"**

- If wrong value → wrong behavior/system/data: **FAIL-FAST**
- If wrong value → suboptimal performance: **Defaults OK**
- If uncertain: **FAIL-FAST** (safer default)

This prevents silent failures from typos and ensures configuration errors are caught immediately with clear error messages.

## Avoid Circular Dependencies Between Modules

The rule, rationale, and benefits are language-agnostic: see [Avoid Circular Dependencies Between Modules](../../principles/module_organization.md#avoid-circular-dependencies-between-modules). TypeScript-specific examples follow.

**Avoid this (circular dependencies):**
```typescript
// file: userManager.ts
import { getUserOrders } from './orderManager.js';  // Bad: circular import

export function getUserData(userId: string): UserData {
    const orders = getUserOrders(userId);
    return { userId, orders };
}

// file: orderManager.ts
import { getUserData } from './userManager.js';  // Bad: circular import

export function getUserOrders(userId: string): Order[] {
    const userData = getUserData(userId);
    return userData.orders;
}
```

**Prefer this (clear hierarchy with shared utilities):**
```typescript
// file: databaseUtils.ts (base utility - no dependencies)
export function fetchUser(userId: string): User {
    return { userId, name: "John" };
}

export function fetchOrdersForUser(userId: string): Order[] {
    return [{ orderId: "123", userId }];
}

// file: userManager.ts (application layer - uses utilities)
import { fetchUser, fetchOrdersForUser } from './databaseUtils.js';

export function getUserWithOrders(userId: string): UserWithOrders {
    const user = fetchUser(userId);
    const orders = fetchOrdersForUser(userId);
    return { user, orders };
}

// file: orderManager.ts (application layer - uses utilities)
import { fetchOrdersForUser } from './databaseUtils.js';

export function getOrdersByUser(userId: string): Order[] {
    return fetchOrdersForUser(userId);
}
```

## Extract Uniformly Available Functionality into Separate Modules

The dual-purpose principle, progressive-extraction metrics and thresholds, call-depth limits, and the deep-call-chain anti-pattern are language-agnostic: see [Extract Uniformly Available Functionality into Separate Modules](../../principles/module_organization.md#extract-uniformly-available-functionality-into-separate-modules). One TypeScript-specific addition to "when NOT to extract": TypeScript-specific transformations that don't add business value. TypeScript-specific examples follow.

**Deep call chain detection:**
```typescript
// ❌ VIOLATION: Deep call chain (must trace through 4 functions)
function processData(data: Data): Data | null {
    return finalizeData(data);
}

function finalizeData(data: Data): Data | null {
    return applyRules(data);
}

function applyRules(data: Data): Data | null {
    return validateData(data);
}

function validateData(data: Data): Data | null {
    return data.valid ? data : null;
}

// ✅ CORRECT: Flat orchestration (clear flow)
function validateData(data: Data): Data | null {
    return data.valid ? data : null;
}

function applyBusinessRules(data: Data): Data {
    // Actual transformation logic here
    return { ...data, processed: true };
}

function formatOutput(data: Data): string {
    // Actual formatting logic here
    return JSON.stringify(data);
}

function aggregateUserMetrics(data: Data): string | null {
    // Clear orchestration with explicit steps
    const validatedData = validateData(data);
    if (!validatedData) {
        return null;
    }

    const processed = applyBusinessRules(validatedData);
    const formatted = formatOutput(processed);
    return formatted;
}
```

**When NOT to extract:**

- Functionality is truly domain-specific
- Only used in test code
- TypeScript-specific transformations that don't add business value

**Examples:**

**Avoid this (deep nesting, duplication violates metrics):**
```typescript
// userProcessor.ts - 4+ levels deep, duplicated logic
function processUser(userData: UserData): ProcessedUser {
    const validated = validateUserData(userData);
    const formatted = formatUserDisplay(validated);
    const final = applyBusinessRules(formatted);
    return storeUserResult(final);  // 4 levels deep!
}

function formatPhoneNumber(phone: string): string {  // Used in 6+ places - violates 5+ rule
    return phone.replace(/-/g, '').replace(/\(/g, '').replace(/\)/g, '');
}

// orderProcessor.ts
function formatPhoneNumber(phone: string): string {  // Duplication!
    return phone.replace(/-/g, '').replace(/\(/g, '').replace(/\)/g, '');
}

// inventoryProcessor.ts
function formatPhoneNumber(phone: string): string {  // More duplication!
    return phone.replace(/-/g, '').replace(/\(/g, '').replace(/\)/g, '');
}
```

**Prefer this (progressive extraction applied):**
```typescript
// phoneFormatting.ts - Extracted once the repetition became a burden
export function formatPhoneNumber(phone: string): string {
    return phone.replace(/-/g, '').replace(/\(/g, '').replace(/\)/g, '');
}

export function normalizePhoneDigits(phone: string): string {
    return phone.replace(/\D/g, '');
}

// emailValidation.ts - Clear purpose from module name
export function validateEmailFormat(email: string): boolean {
    return email.includes('@') && email.includes('.');
}

export function extractDomainFromEmail(email: string): string | null {
    const atIndex = email.indexOf('@');
    return atIndex !== -1 ? email.substring(atIndex + 1) : null;
}

// userDataProcessing.ts
import { formatPhoneNumber } from './phoneFormatting.js';

export function formatUserDisplay(userData: UserData): string {
    const cleanPhone = formatPhoneNumber(userData.phone || '');
    return `${userData.name} - ${cleanPhone}`;
}

// userProcessor.ts - Flat structure (depth = 1)
import { validateEmailFormat } from './emailValidation.js';
import { formatUserDisplay } from './userDataProcessing.js';

export function formatActiveUserDisplay(userData: UserData): string | null {
    if (!validateEmailFormat(userData.email)) {
        return null;
    }
    if (!userData.active) {
        return null;
    }
    return formatUserDisplay(userData);
}
```

For naming the extracted modules, see [Module Naming Guidelines](../../principles/module_naming.md).

## Use ES Modules Only

**STRICT IMPORT POLICY** - Always use modern ES module syntax for clarity and compatibility:

- **Always use ES6+ import/export syntax** (`import`/`export`)
- **NEVER use CommonJS** (`require`/`module.exports`) in new TypeScript code
- **Use explicit named imports** for better tree shaking and clarity
- **Avoid default exports** in favor of named exports for better refactoring support

**Enforcement Rules:**

- **Any CommonJS usage MUST be converted** to ES modules immediately
- **Use named exports** to make dependencies explicit
- **Import only what you need** for better tree shaking
- **Use explicit file extensions** when necessary for Node.js ESM

**Examples:**

**Avoid this (CommonJS):**
```typescript
// Bad: CommonJS syntax
const { processData } = require('./dataProcessor');
const utils = require('./utils');

// Bad: CommonJS export
module.exports = {
    processUser,
    validateInput
};
```

**Avoid this (default exports):**
```typescript
// userProcessor.ts
export default function processUser(userData: UserData): ProcessedUser {
    // Implementation
}

// main.ts
import processUser from './userProcessor.js';  // Bad: unclear what's being imported
import somethingElse from './userProcessor.js';  // Bad: can be renamed arbitrarily
```

**Prefer this (named ES module imports/exports):**
```typescript
// userProcessor.ts - Named exports
export function buildUserRecord(userData: UserData): ProcessedUser {
    // Implementation
}

export function validateUser(userData: UserData): boolean {
    // Implementation
}

// main.ts - Named imports
import { buildUserRecord, validateUser } from './userProcessor.js';
import { formatPhoneNumber } from './phoneFormatting.js';

// Usage
const user = buildUserRecord(userData);
const isValid = validateUser(userData);
```

**Specific import patterns:**

```typescript
// Import specific functions
import { calculateTax, formatCurrency } from './taxUtils.js';

// Import with alias to avoid naming conflicts
import { validate as validateUser } from './userValidation.js';
import { validate as validateOrder } from './orderValidation.js';

// Import all named exports (use sparingly)
import * as DateUtils from './dateUtils.js';

// Import for side effects only
import './polyfills.js';

// Dynamic imports for code splitting
const { heavyComputation } = await import('./heavyComputations.js');
```

**Benefits of ES modules with named exports:**

- **Clear dependency tracking**: Easy to see exactly what functions are being used
- **Better tree shaking**: Bundlers can eliminate unused code more effectively
- **Improved refactoring**: IDEs can safely rename exports and update all imports
- **No naming ambiguity**: Import names match export names
- **Better autocomplete**: IDEs provide better suggestions with named imports
- **Future-proof**: ES modules are the standard and have better tooling support

## Split a Module on Its Responsibilities

Split a module when it serves more than one purpose: see [Split a Module on Its Responsibilities](../../principles/module_organization.md#split-a-module-on-its-responsibilities) for the language-agnostic rule. TypeScript adds one reason of its own to keep modules focused:

- **Better TypeScript performance**: Smaller files compile faster

TypeScript-specific examples follow.

**Avoid this (one module, six responsibilities):**
```typescript
// dataProcessor.ts
export function loadData(): Data {
    // reads the CSV
}

export function validateData(): boolean {
    // checks the schema
}

export function transformData(): TransformedData {
    // converts to the target format
}

export function saveData(): void {
    // writes the result
}

export function generateReport(): Report {
    // summarizes the result
}

export function sendEmail(): void {
    // notifies the recipient
}
```

**Prefer this (one purpose per module):**
```typescript
// dataLoader.ts
export function loadCsvData(filePath: string): RawData {
    // focused on data loading only
}

// dataValidator.ts
export function validateSchema(data: RawData): boolean {
    // focused on validation only
}

// dataTransformer.ts
export function transformToFormat(data: RawData, targetFormat: string): TransformedData {
    // focused on transformation only
}

// reportGenerator.ts
export function generateSummaryReport(data: TransformedData): Report {
    // focused on reporting only
}

// emailSender.ts
export function sendNotificationEmail(recipient: string, content: string): Promise<void> {
    // focused on email sending only
}

// mainProcessor.ts
import { loadCsvData } from './dataLoader.js';
import { validateSchema } from './dataValidator.js';
import { transformToFormat } from './dataTransformer.js';
import { generateSummaryReport } from './reportGenerator.js';
import { sendNotificationEmail } from './emailSender.js';

export async function loadCsvAndEmailReport(filePath: string): Promise<void> {
    const data = loadCsvData(filePath);

    if (!validateSchema(data)) {
        throw new Error('Invalid data schema');
    }

    const transformed = transformToFormat(data, 'json');
    const report = generateSummaryReport(transformed);
    await sendNotificationEmail('admin@company.com', report.summary);
}
```

## Directory and Module Naming Guidelines

The semantic naming philosophy, the naming test, generic-name anti-patterns, and the redundant-prefix rule are language-agnostic: see [Module Naming Principles](../../principles/module_naming.md). TypeScript-specific examples use `camelCase` filenames (with the `.ts` extension).

**Good module names (directory provides domain context):**

```typescript
// Payment domain (directory: src/paymentProcessing/)
stripeProcessor.ts            // No redundant "payment" prefix
validation.ts                 // Directory context provides domain
refundHandler.ts              // Clean, specific purpose

// User domain (directory: src/userManagement/)
profileManager.ts             // No redundant "user" prefix
authentication.ts             // Directory context is clear
permissionChecker.ts          // Specific responsibility

// Configuration domain (directory: src/configuration/)
databaseSettings.ts           // No redundant "config" prefix
apiEndpoints.ts               // Directory provides context
featureFlags.ts               // Clean, descriptive name
```

**Anti-pattern examples (redundant naming):**

```typescript
// AVOID: redundant prefixes when directory provides context
src/configuration/configLoader.ts           // redundant "config"
src/userManagement/userProfile.ts           // redundant "user"
src/paymentProcessing/paymentStripe.ts      // redundant "payment"

// PREFER: let directory provide context
src/configuration/loader.ts                  // clear and concise
src/userManagement/profile.ts                // directory provides context
src/paymentProcessing/stripeIntegration.ts   // specific without redundancy
```