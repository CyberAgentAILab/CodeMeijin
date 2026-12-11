# TypeScript Logging Best Practices

This document outlines best practices for implementing logging in TypeScript and JavaScript projects.

## Table of Contents

- [Basic Setup](#basic-setup)
- [Log Levels](#log-levels)
- [Best Practices](#best-practices)
- [Configuration Examples](#configuration-examples)
- [Production Setup](#production-setup)
- [Common Pitfalls](#common-pitfalls)

## Basic Setup

### Never Use `console.log` in Production Code

Always use a structured logging library instead of `console.log` statements:

```typescript
// ❌ Avoid: console.log in production code
console.log('User logged in:', userId);
console.error('Failed to process payment:', error);

// ✅ Prefer: Structured logging library
logger.info('User logged in', { userId });
logger.error('Failed to process payment', { error: error.message });
```

### Recommended Logging Libraries

For **Node.js** applications:

- **[Pino](https://github.com/pinojs/pino)**: Fast, low-overhead structured logging
- **[Winston](https://github.com/winstonjs/winston)**: Feature-rich, highly configurable
- **[Bunyan](https://github.com/trentm/node-bunyan)**: Structured JSON logging

For **Browser** applications:

- **[loglevel](https://github.com/pimterry/loglevel)**: Minimal logging for browsers
- **Console API**: Acceptable for browser-only code with proper wrappers

### Create Logger Instance

Configure logging at the module level with named loggers:

```typescript
// logger.ts
import pino from 'pino';

export const logger = pino({
    level: process.env.LOG_LEVEL || 'info',
    transport: process.env.NODE_ENV !== 'production'
        ? { target: 'pino-pretty', options: { colorize: true } }
        : undefined
});

// userService.ts
import { logger } from './logger.js';

const serviceLogger = logger.child({ service: 'user-service' });

export function createUser(userData: UserData): User {
    serviceLogger.info('Creating user', { email: userData.email });
    // Implementation
}
```

## Log Levels

For the language-agnostic guide to what each level means and when to use it, see [Log Levels](../../principles/logging.md#log-levels). Pino exposes `trace`, `debug`, `info`, `warn`, `error`, and `fatal`:

| Level | Example |
|-------|---------|
| **trace** | `logger.trace({ requestId }, 'Processing database query')` |
| **debug** | `logger.debug({ userId }, 'Validating user permissions')` |
| **info** | `logger.info({ userId }, 'User logged in successfully')` |
| **warn** | `logger.warn({ remaining }, 'API rate limit approaching')` |
| **error** | `logger.error({ error }, 'Failed to connect to database')` |
| **fatal** | `logger.fatal('Out of memory, shutting down')` |

## Best Practices

### 1. Use Named Loggers with Context

Create child loggers with context for better organization:

```typescript
// ✅ Good: Named logger with context
const logger = pino({ name: 'payment-processor' });
const requestLogger = logger.child({ requestId: req.id });

requestLogger.info({ userId }, 'Processing payment');

// ❌ Avoid: Root logger without context
logger.info('Processing payment');
```

### 2. Structured Logging with Objects

Log structured data as objects, not string interpolation:

```typescript
// ✅ Good: Structured logging with objects
logger.info({ userId, action: 'login', ip: request.ip }, 'User action');

// ❌ Avoid: String interpolation
logger.info(`User ${userId} performed ${action} from ${request.ip}`);
```

**Benefits of structured logging:**

- **Searchable**: Query logs by specific fields
- **Parseable**: Machine-readable for log aggregation tools
- **Type-safe**: TypeScript can validate log field types
- **Efficient**: No string concatenation overhead

### 3. Include Relevant Context

Add context that helps with debugging and monitoring:

```typescript
// ✅ Good: Rich context
logger.info({
    userId: user.id,
    orderId: order.id,
    amount: order.total,
    currency: order.currency,
    duration: Date.now() - startTime
}, 'Order processed successfully');

// ❌ Less helpful: Minimal context
logger.info('Order processed');
```

### 4. Exception Logging

Log exceptions with their stack trace and context (see [Log Exceptions With Stack Trace and Context](../../principles/logging.md#log-exceptions-with-stack-trace-and-context)). In TypeScript, narrow `unknown` errors to `Error` before extracting `.message`/`.stack`:

```typescript
// ✅ Good: Proper error logging
try {
    await processPayment(paymentData);
} catch (error) {
    logger.error({
        error: error instanceof Error ? error.message : String(error),
        stack: error instanceof Error ? error.stack : undefined,
        paymentId: paymentData.id
    }, 'Failed to process payment');
    throw error;
}

// ❌ Avoid: Logging error object directly
try {
    await processPayment(paymentData);
} catch (error) {
    logger.error(error);  // May not serialize properly
    throw error;
}
```

**Error logging helper:**
```typescript
function logError(logger: Logger, error: unknown, context: Record<string, unknown>): void {
    if (error instanceof Error) {
        logger.error({
            ...context,
            error: error.message,
            stack: error.stack,
            name: error.name
        }, 'Error occurred');
    } else {
        logger.error({
            ...context,
            error: String(error)
        }, 'Unknown error occurred');
    }
}

// Usage
try {
    await processPayment(paymentData);
} catch (error) {
    logError(logger, error, { paymentId: paymentData.id });
    throw error;
}
```

### 5. Never Log Sensitive Data

Never log passwords, tokens, credit cards, or personal information (see [Never Log Sensitive Data](../../principles/logging.md#never-log-sensitive-data)). In TypeScript, mask fields inline or apply a typed redaction helper:

```typescript
// ✅ Good: Masked or omitted sensitive data
logger.info({
    userId: user.id,
    email: user.email.replace(/(.{3}).*(@.*)/, '$1***$2')  // Partially masked
}, 'User authentication successful');

// ❌ Dangerous: Logging sensitive data
logger.info({
    userId: user.id,
    password: user.password,  // NEVER log passwords!
    creditCard: user.paymentMethod  // NEVER log credit cards!
}, 'User logged in');
```

**Redaction helper:**
```typescript
function redactSensitiveData<T extends Record<string, unknown>>(data: T): T {
    const sensitiveFields = ['password', 'token', 'secret', 'creditCard', 'apiKey'];
    const redacted = { ...data };

    for (const field of sensitiveFields) {
        if (field in redacted) {
            redacted[field] = '[REDACTED]';
        }
    }

    return redacted;
}

// Usage
logger.info(redactSensitiveData({ userId, password, email }), 'User logged in');
```

### 6. Use Log Sampling for High-Volume Events

For high-frequency logs, use sampling to reduce volume:

```typescript
// ✅ Good: Sample high-frequency logs
let requestCount = 0;

function logSampledRequest(request: Request): void {
    requestCount++;

    // Log every 100th request
    if (requestCount % 100 === 0) {
        logger.info({
            totalRequests: requestCount,
            endpoint: request.url
        }, 'Request sample');
    }

    // Process request...
}

// ✅ Good: Always log errors regardless of sampling
function logAndDispatchRequest(request: Request): void {
    try {
        // Process request...
    } catch (error) {
        logger.error({ error, url: request.url }, 'Request failed');  // Always log errors
        throw error;
    }
}
```

## Configuration Examples

### Simple Pino Setup

```typescript
// logger.ts
import pino from 'pino';

export const logger = pino({
    level: process.env.LOG_LEVEL || 'info',
    formatters: {
        level: (label) => {
            return { level: label };
        }
    },
    timestamp: pino.stdTimeFunctions.isoTime
});
```

### Winston Setup with Multiple Transports

```typescript
// logger.ts
import winston from 'winston';

const logger = winston.createLogger({
    level: process.env.LOG_LEVEL || 'info',
    format: winston.format.combine(
        winston.format.timestamp(),
        winston.format.errors({ stack: true }),
        winston.format.json()
    ),
    transports: [
        // Console transport for development
        new winston.transports.Console({
            format: winston.format.combine(
                winston.format.colorize(),
                winston.format.simple()
            )
        }),
        // File transport for errors
        new winston.transports.File({
            filename: 'logs/error.log',
            level: 'error',
            maxsize: 10485760,  // 10MB
            maxFiles: 5
        }),
        // File transport for all logs
        new winston.transports.File({
            filename: 'logs/combined.log',
            maxsize: 10485760,  // 10MB
            maxFiles: 10
        })
    ]
});

export { logger };
```

## Production Setup

### Environment-Based Configuration

```typescript
// logger.ts
import pino from 'pino';

interface LoggerConfig {
    level: string;
    prettyPrint: boolean;
    redact: string[];
}

function getLoggerConfig(): LoggerConfig {
    const environment = process.env.NODE_ENV || 'development';

    if (environment === 'production') {
        return {
            level: 'info',
            prettyPrint: false,
            redact: ['password', 'token', 'apiKey', 'secret']
        };
    }

    if (environment === 'test') {
        return {
            level: 'silent',  // No logs during testing
            prettyPrint: false,
            redact: []
        };
    }

    // Development
    return {
        level: 'debug',
        prettyPrint: true,
        redact: ['password', 'token', 'apiKey', 'secret']
    };
}

const config = getLoggerConfig();

export const logger = pino({
    level: config.level,
    redact: config.redact,
    transport: config.prettyPrint
        ? { target: 'pino-pretty', options: { colorize: true } }
        : undefined
});
```

### Cloud Logging Integration

#### AWS CloudWatch

```typescript
// logger.ts
import pino from 'pino';
import pinoCloudwatch from 'pino-cloudwatch';

const cloudwatchStream = pinoCloudwatch({
    logGroupName: '/aws/lambda/my-service',
    logStreamName: `${process.env.AWS_LAMBDA_FUNCTION_VERSION}`,
    awsRegion: process.env.AWS_REGION || 'us-east-1'
});

export const logger = pino({
    level: 'info'
}, cloudwatchStream);
```

#### Google Cloud Logging

```typescript
// logger.ts
import pino from 'pino';
import { LoggingPino } from '@google-cloud/logging-pino';

const loggingPino = new LoggingPino({
    projectId: process.env.GCP_PROJECT_ID,
    logName: 'my-service-log'
});

export const logger = pino(loggingPino.stream);
```

## Common Pitfalls

### 1. Avoid Synchronous Logging in Production

```typescript
// ❌ Bad: Synchronous logging (blocks event loop)
import pino from 'pino';
const logger = pino({ sync: true });

// ✅ Good: Asynchronous logging (non-blocking)
import pino from 'pino';
const logger = pino();  // Async by default
```

### 2. Don't Configure Logging in Libraries

Libraries should not configure logging - let the application do it (see [Do Not Configure Logging in Libraries](../../principles/logging.md#do-not-configure-logging-in-libraries)). In TypeScript, accept a logger as a dependency or export an unconfigured named instance:

```typescript
// In library code - ✅ Good
import pino from 'pino';

// Accept logger as dependency
export function aggregateMetrics(data: RawMetrics, logger: pino.Logger): AggregatedMetrics {
    logger.debug({ dataSize: data.length }, 'Aggregating metrics');
    // Implementation
}

// Or export logger instance for application to configure
export const logger = pino({ name: 'my-library' });

// In library code - ❌ Bad
import pino from 'pino';

// Don't configure logging in libraries
const logger = pino({
    level: 'debug',
    transport: { target: 'pino-pretty' }
});
```

### 3. Avoid Expensive Operations in Log Messages

Guard expensive work behind a level check (see [Guard Expensive Operations in Log Calls](../../principles/logging.md#guard-expensive-operations-in-log-calls)). In TypeScript, use `logger.isLevelEnabled()`, or let Pino serialize objects lazily:

```typescript
// ❌ Bad: Expensive operation always executed
logger.debug('Data:', JSON.stringify(largeObject));

// ✅ Good: Check log level first
if (logger.isLevelEnabled('debug')) {
    logger.debug({ data: JSON.stringify(largeObject) }, 'Serializing metrics payload');
}

// ✅ Better: Let logger handle serialization
logger.debug({ data: largeObject }, 'Serializing metrics payload');  // Pino serializes efficiently
```

### 4. Don't Use Template Literals in Log Messages

```typescript
// ❌ Bad: Template literals create strings unconditionally
logger.info(`User ${userId} logged in from ${ipAddress}`);

// ✅ Good: Structured logging with objects
logger.info({ userId, ipAddress }, 'User logged in');
```

## Testing with Logging

### Mock Logger for Tests

```typescript
// testLogger.ts
import pino from 'pino';

export function createTestLogger(): pino.Logger {
    return pino({
        level: 'silent'  // No output during tests
    });
}

// Or capture logs for assertions
export function createCapturingLogger(): { logger: pino.Logger; logs: pino.LogEvent[] } {
    const logs: pino.LogEvent[] = [];

    const logger = pino({
        level: 'trace',
        transport: {
            target: 'pino/file',
            options: {
                destination: 1,  // stdout
                sync: false
            }
        }
    });

    return { logger, logs };
}
```

### Test Logger Output

```typescript
// userService.test.ts
import { describe, it, expect } from 'vitest';
import { createUser } from './userService.js';
import { createTestLogger } from './testLogger.js';

describe('createUser', () => {
    it('should log user creation', () => {
        const logger = createTestLogger();
        const logSpy = vi.spyOn(logger, 'info');

        createUser({ email: 'test@example.com' }, logger);

        expect(logSpy).toHaveBeenCalledWith(
            expect.objectContaining({ email: 'test@example.com' }),
            'Creating user'
        );
    });
});
```

## Framework Integration Examples

### Express.js Application

```typescript
// app.ts
import express from 'express';
import pino from 'pino';
import pinoHttp from 'pino-http';

const logger = pino();
const app = express();

// Add request logging middleware
app.use(pinoHttp({ logger }));

app.get('/users/:id', (req, res) => {
    req.log.info({ userId: req.params.id }, 'Fetching user');
    // Handler logic
});

app.listen(3000, () => {
    logger.info('Server listening on port 3000');
});
```

### NestJS Application

```typescript
// logger.service.ts
import { Injectable, LoggerService } from '@nestjs/common';
import pino from 'pino';

@Injectable()
export class PinoLoggerService implements LoggerService {
    private readonly logger = pino();

    log(message: string, context?: string): void {
        this.logger.info({ context }, message);
    }

    error(message: string, trace?: string, context?: string): void {
        this.logger.error({ context, trace }, message);
    }

    warn(message: string, context?: string): void {
        this.logger.warn({ context }, message);
    }

    debug(message: string, context?: string): void {
        this.logger.debug({ context }, message);
    }
}

// main.ts
import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module.js';
import { PinoLoggerService } from './logger.service.js';

async function bootstrap(): Promise<void> {
    const app = await NestFactory.create(AppModule, {
        logger: new PinoLoggerService()
    });
    await app.listen(3000);
}

bootstrap();
```

## Conclusion

Proper logging is essential for debugging, monitoring, and maintaining TypeScript applications. Follow these best practices to implement effective logging that helps rather than hinders your development and operations workflow.

**Remember:**

- Use structured logging libraries, never `console.log` in production
- Log structured data as objects for searchability
- Choose appropriate log levels
- Include relevant context
- Never log sensitive information
- Use environment-based configuration
- Test your logging in development and staging environments
