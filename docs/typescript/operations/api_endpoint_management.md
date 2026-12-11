# API Endpoint Management Guidelines

This document provides best practices for managing API endpoints in TypeScript applications, focusing on safety, maintainability, and scalability.

## Core Principles

**CENTRALIZED CONFIGURATION** - All API endpoints must be defined in a central location:

- **Never hardcode endpoint URLs** in service files or components
- **Use a dedicated configuration module** for all API endpoints
- **Support multiple environments** (development, staging, production)
- **Type-safe endpoint definitions** using TypeScript features
- **Single source of truth** for all API communication

## Recommended Approach: Centralized Configuration Module

### File Location and Organization

Create a dedicated configuration module in a location that makes sense for your project:

**Common options:**

- `src/config/api.ts` - Standard configuration directory
- `src/constants/api.ts` - With other application constants
- `src/api/endpoints.ts` - Within API-related code
- `src/services/api-config.ts` - Near service layer

Choose based on your project structure. The key is **consistency** - all endpoints in one place.

### Basic Structure

Create a dedicated configuration module that exports endpoint constants:

```typescript
// Example: src/config/api.ts
// (use whatever path fits your project structure)

// Base URL can be environment-specific
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

// Export all endpoints as a frozen constant object
export const API_ENDPOINTS = {
  // User management
  USER_LOGIN: `${API_BASE_URL}/auth/login`,
  USER_LOGOUT: `${API_BASE_URL}/auth/logout`,
  USER_PROFILE: `${API_BASE_URL}/users/profile`,

  // Product management
  PRODUCTS_LIST: `${API_BASE_URL}/products`,
  PRODUCT_DETAIL: `${API_BASE_URL}/products/:id`,

  // Order management
  ORDERS_CREATE: `${API_BASE_URL}/orders`,
  ORDERS_LIST: `${API_BASE_URL}/orders`,
  ORDER_DETAIL: `${API_BASE_URL}/orders/:id`,
} as const;

// Type for endpoint keys (enables autocomplete)
export type ApiEndpoint = keyof typeof API_ENDPOINTS;
```

### Usage in Service Files

```typescript
// src/services/userService.ts
import { API_ENDPOINTS } from '../config/api';

export async function loginUser(
  email: string,
  password: string
): Promise<AuthResponse> {
  const response = await fetch(API_ENDPOINTS.USER_LOGIN, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });

  return response.json();
}

export async function getUserProfile(userId: string): Promise<UserProfile> {
  // For parameterized endpoints, replace the placeholder
  const url = API_ENDPOINTS.USER_PROFILE.replace(':id', userId);
  const response = await fetch(url);
  return response.json();
}
```

## Advanced Patterns

### Pattern 1: Environment-Specific Configuration

For applications with multiple environments:

```typescript
// src/config/api.ts

interface ApiConfig {
  baseUrl: string;
  timeout: number;
  retryAttempts: number;
}

const environments: Record<string, ApiConfig> = {
  development: {
    baseUrl: 'http://localhost:3000/api',
    timeout: 30000,
    retryAttempts: 3,
  },
  staging: {
    baseUrl: 'https://staging-api.example.com/api',
    timeout: 15000,
    retryAttempts: 2,
  },
  production: {
    baseUrl: 'https://api.example.com/api',
    timeout: 10000,
    retryAttempts: 1,
  },
};

const currentEnv = import.meta.env.MODE || 'development';
const config = environments[currentEnv];

export const API_CONFIG = {
  BASE_URL: config.baseUrl,
  TIMEOUT: config.timeout,
  RETRY_ATTEMPTS: config.retryAttempts,
} as const;

export const API_ENDPOINTS = {
  USER_LOGIN: `${API_CONFIG.BASE_URL}/auth/login`,
  USER_PROFILE: `${API_CONFIG.BASE_URL}/users/profile`,
  PRODUCTS_LIST: `${API_CONFIG.BASE_URL}/products`,
} as const;
```

### Pattern 2: Endpoint Builder Functions

For complex APIs with dynamic routing:

```typescript
// src/config/api.ts

const API_BASE_URL = '/api';

// Static endpoints
export const API_ENDPOINTS = {
  USER_LOGIN: `${API_BASE_URL}/auth/login`,
  PRODUCTS_LIST: `${API_BASE_URL}/products`,
} as const;

// Dynamic endpoint builders
export const buildEndpoint = {
  userProfile: (userId: string) => `${API_BASE_URL}/users/${userId}`,

  productDetail: (productId: string) =>
    `${API_BASE_URL}/products/${productId}`,

  orderWithStatus: (orderId: string, status: string) =>
    `${API_BASE_URL}/orders/${orderId}?status=${status}`,

  paginatedProducts: (page: number, limit: number) =>
    `${API_BASE_URL}/products?page=${page}&limit=${limit}`,
} as const;
```

Usage:

```typescript
// src/services/userService.ts
import { buildEndpoint } from '../config/api';

export async function getUserProfile(userId: string): Promise<UserProfile> {
  const url = buildEndpoint.userProfile(userId);
  const response = await fetch(url);
  return response.json();
}
```

### Pattern 3: Type-Safe Endpoint Registry

For large applications requiring strict type safety:

```typescript
// src/config/api.ts

// Define endpoint metadata with types
interface EndpointConfig {
  readonly path: string;
  readonly method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  readonly requiresAuth: boolean;
}

const API_BASE_URL = '/api';

export const API_REGISTRY = {
  // Authentication
  AUTH_LOGIN: {
    path: `${API_BASE_URL}/auth/login`,
    method: 'POST',
    requiresAuth: false,
  },
  AUTH_LOGOUT: {
    path: `${API_BASE_URL}/auth/logout`,
    method: 'POST',
    requiresAuth: true,
  },

  // Users
  USER_PROFILE: {
    path: `${API_BASE_URL}/users/profile`,
    method: 'GET',
    requiresAuth: true,
  },
  USER_UPDATE: {
    path: `${API_BASE_URL}/users/profile`,
    method: 'PUT',
    requiresAuth: true,
  },

  // Products
  PRODUCTS_LIST: {
    path: `${API_BASE_URL}/products`,
    method: 'GET',
    requiresAuth: false,
  },
} as const satisfies Record<string, EndpointConfig>;

export type ApiEndpointKey = keyof typeof API_REGISTRY;
```

Usage with helper function:

```typescript
// src/services/apiClient.ts
import { API_REGISTRY, type ApiEndpointKey } from '../config/api';

export async function apiRequest<T>(
  endpointKey: ApiEndpointKey,
  options?: RequestInit
): Promise<T> {
  const endpoint = API_REGISTRY[endpointKey];

  const headers = new Headers(options?.headers);
  if (endpoint.requiresAuth) {
    const token = getAuthToken();
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(endpoint.path, {
    ...options,
    method: endpoint.method,
    headers,
  });

  return response.json();
}

// Usage
const user = await apiRequest<UserProfile>('USER_PROFILE');
```

## Security Best Practices

### 1. Never Expose Sensitive Information

```typescript
// ❌ AVOID: Hardcoding API keys or secrets
const API_ENDPOINTS = {
  PAYMENT: 'https://api.stripe.com/v1/charges?key=sk_live_abc123',
};

// ✅ PREFER: Use environment variables
const STRIPE_KEY = import.meta.env.VITE_STRIPE_KEY;
const API_ENDPOINTS = {
  PAYMENT: 'https://api.stripe.com/v1/charges',
};
```

### 2. Validate Base URLs

```typescript
// src/config/api.ts

function validateApiBaseUrl(url: string): string {
  if (!url) {
    throw new Error('API_BASE_URL is not configured');
  }

  try {
    new URL(url);
  } catch {
    throw new Error(`Invalid API_BASE_URL: ${url}`);
  }

  return url;
}

const API_BASE_URL = validateApiBaseUrl(
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:3000/api'
);
```

### 3. Support HTTPS in Production

```typescript
// src/config/api.ts

const isDevelopment = import.meta.env.MODE === 'development';
const protocol = isDevelopment ? 'http' : 'https';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ||
  `${protocol}://localhost:3000/api`;
```

## Anti-Patterns to Avoid

### ❌ Anti-Pattern 1: Hardcoded URLs in Components

```typescript
// ❌ BAD: Hardcoded in component
function LoginForm() {
  const handleLogin = async () => {
    const response = await fetch('http://localhost:3000/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  };
}
```

### ❌ Anti-Pattern 2: Scattered String Concatenation

```typescript
// ❌ BAD: Building URLs inline throughout codebase
const response = await fetch(`/api/users/${userId}/orders`);
const response2 = await fetch(`/api/users/${userId}/profile`);
```

### ❌ Anti-Pattern 3: Magic Strings

```typescript
// ❌ BAD: Magic strings make refactoring difficult
function getEndpoint(type: string) {
  if (type === 'login') return '/api/auth/login';
  if (type === 'logout') return '/api/auth/logout';
}
```

## Environment Variables Setup

### Vite Configuration (.env files)

```bash
# .env.development
VITE_API_BASE_URL=http://localhost:3000/api

# .env.staging
VITE_API_BASE_URL=https://staging-api.example.com/api

# .env.production
VITE_API_BASE_URL=https://api.example.com/api
```

### TypeScript Type Safety for Environment Variables

```typescript
// src/env.d.ts
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string;
  readonly VITE_AUTH_DOMAIN: string;
  readonly VITE_APP_VERSION: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
```

## Testing Considerations

### Mocking Endpoints in Tests

```typescript
// tests/config/api.test.ts
import { describe, it, expect, vi } from 'vitest';
import { API_ENDPOINTS } from '../src/config/api';

describe('API Configuration', () => {
  it('should have all required endpoints', () => {
    expect(API_ENDPOINTS.USER_LOGIN).toBeDefined();
    expect(API_ENDPOINTS.PRODUCTS_LIST).toBeDefined();
  });

  it('should use correct base URL', () => {
    expect(API_ENDPOINTS.USER_LOGIN).toContain('/api/');
  });
});
```

### Mock Server Setup

```typescript
// tests/setup.ts
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';
import { API_ENDPOINTS } from '../src/config/api';

export const server = setupServer(
  http.post(API_ENDPOINTS.USER_LOGIN, () => {
    return HttpResponse.json({ token: 'mock-token' });
  }),

  http.get(API_ENDPOINTS.PRODUCTS_LIST, () => {
    return HttpResponse.json([{ id: 1, name: 'Product 1' }]);
  })
);
```

## Migration Strategy

When migrating from hardcoded endpoints to centralized configuration:

1. **Audit**: Search codebase for all `fetch()`, `axios()`, or API client calls
2. **Extract**: Identify all unique endpoint URLs
3. **Centralize**: Create a dedicated config module with all endpoints
4. **Replace**: Update all service files to import from config
5. **Test**: Verify all API calls still work correctly
6. **Document**: Update team documentation with new patterns

## Checklist for Endpoint Management

- [ ] All API endpoints defined in a centralized configuration module
- [ ] Base URL uses environment variables
- [ ] No hardcoded URLs in service files or components
- [ ] Type-safe endpoint access with TypeScript
- [ ] Environment-specific configurations for dev/staging/prod
- [ ] API configuration is testable and mockable
- [ ] Documentation updated with usage examples
- [ ] Security review completed (no exposed secrets)

## Benefits of This Approach

**Maintainability:**

- Single place to update when API structure changes
- Easy to audit all API endpoints
- Refactoring is safe and straightforward

**Type Safety:**

- TypeScript autocomplete for all endpoints
- Compile-time errors for typos
- Type-safe endpoint builders

**Environment Management:**

- Easy switching between environments
- No code changes needed for deployment
- Environment-specific timeouts and retries

**Testing:**

- Mock endpoints consistently across tests
- Easy to test API configuration
- Predictable behavior in test environments

**Security:**

- No hardcoded secrets in source code
- Centralized validation of URLs
- HTTPS enforcement in production

**Developer Experience:**

- Clear, discoverable API structure
- IDE autocomplete for endpoint names
- Reduced cognitive load - no need to remember URLs
