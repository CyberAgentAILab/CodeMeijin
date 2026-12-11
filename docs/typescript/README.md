# TypeScript Clean Code Guidelines

Use this guide to apply the [Shared Clean Code Principles](../principles/README.md)
to TypeScript code. Start with those principles for the rules and their reasons;
use the pages below for TypeScript examples and tool configuration.

## Guidelines Documentation

| When you need to… | Read |
|---|---|
| Design a function: choose names, parameters, returns, and responsibilities | [Function Design](coding/function_design.md) |
| Reduce nesting or decide between classes and functions | [Code Structure](coding/code_structure.md) |
| Organize imports, exports, and module dependencies | [Module Organization](coding/module_organization.md) |
| Configure strict types or choose interfaces, generics, and type guards | [TypeScript Specific](coding/typescript_specific.md) |
| Design tests and configure ESLint, Prettier, and type checking | [Testing and Quality](coding/testing_and_quality.md) |

## Operations Documentation

| When you need to… | Read |
|---|---|
| Configure structured logs and include diagnostic context | [Logging](operations/logging.md) |
| Configure API URLs for different environments | [API Endpoint Management](operations/api_endpoint_management.md) |

## Tool Setup

1. Apply the [strict compiler settings](coding/typescript_specific.md#strict-typescript-configuration)
   to your project's `tsconfig.json`.
2. Follow [Code Quality Tools Configuration](coding/testing_and_quality.md#code-quality-tools-configuration)
   for ESLint dependencies, its flat config, Prettier, and the project-level
   TypeScript configuration.
3. Define the `package.json` scripts in [Automated Enforcement](coding/testing_and_quality.md#automated-enforcement)
   before running commands such as `npm run lint` or `npm run type-check`.
