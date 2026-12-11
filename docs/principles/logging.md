# Logging Principles

This document captures language-agnostic logging principles shared across all languages.

## Log Levels

Choose the log level that matches the significance of the event. Using consistent levels lets operators filter noise and set alerts on the levels that matter.

| Level | When to Use |
|-------|-------------|
| **TRACE** (where available) | Extremely detailed diagnostic information, finer-grained than DEBUG |
| **DEBUG** | Detailed diagnostic information useful during development or troubleshooting |
| **INFO** | General information about normal program execution (e.g. a user logged in) |
| **WARNING** | Something unexpected happened, but the program is still working (e.g. approaching a rate limit) |
| **ERROR** | A serious problem occurred that prevented an operation from completing |
| **CRITICAL / FATAL** | A very serious error; the program may be unable to continue and may abort |

Reserve the higher levels for events that genuinely warrant attention. In production, disable DEBUG/TRACE output so logs stay signal-rich.

## Never Log Sensitive Data

Never log passwords, tokens, API keys, credit card numbers, or personal information (PII). Logs are frequently shipped to aggregation systems, retained for long periods, and read by many people — anything sensitive that lands in a log is effectively leaked.

Log a non-sensitive identifier instead of the secret itself, or redact/mask the value before it is logged:

```
# Good — identifier only
log.info("User authentication successful", user_id=user_id)

# Good — partially masked
log.info("User authentication successful", email="abc***@example.com")

# Dangerous — never do this
log.info(
    "User logged in with password: %s and credit card: %s",
    password,
    card_number,
)
```

Prefer a central redaction step (a helper or a logger-level redaction list) so sensitive fields cannot slip through by accident.

## Log Exceptions With Stack Trace and Context

When you catch and log an error, include the stack trace and enough surrounding context (relevant identifiers, the operation being attempted) to diagnose the failure without reproducing it. A bare error message with no stack trace or context is hard to act on.

If the current layer cannot handle the error, re-raise/re-throw after logging so it is not silently swallowed.

```
try:
    process_payment(payment)
except SpecificError as error:
    log.error(
        "Failed to process payment",
        error=error.message,
        stack=error.stack,
        payment_id=payment.id,
    )
    raise
```

## Do Not Configure Logging in Libraries

Only the application should configure logging (levels, handlers, formatters, destinations). A library that configures logging on import fights the host application for control and can silently override its settings.

In library code, obtain a named logger (or accept a logger as a dependency) and emit log records, but leave all configuration to the application that consumes the library:

```
# Library code — Good: get a named logger, do not configure it
log = get_logger(module_name)

def library_function():
    log.debug("library_function called")

# Library code — Bad: configuring logging on behalf of the application
configure_root_logging(level=DEBUG)   # don't do this in a library
```

## Guard Expensive Operations in Log Calls

Arguments to a log call are usually evaluated even when the message's level is disabled, so an expensive serialization or computation runs whether or not the record is emitted. Guard such work by checking whether the level is enabled first, or defer the computation to the logging library:

```
# Bad — expensive_serialize() runs even when DEBUG is disabled
log.debug("Data: " + expensive_serialize(data))

# Good — only compute when the level is enabled
if log.is_enabled_for(DEBUG):
    log.debug("Data: " + expensive_serialize(data))
```
