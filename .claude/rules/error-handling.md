# Error Handling Rules

> Unified error handling is the foundation of system reliability. The following rules are mechanically enforced.

## Error Classification

| Category | Meaning | HTTP Status Code | Example |
|----------|---------|------------------|---------|
| `VALIDATION_ERROR` | Invalid user input | 400 | Email format incorrect |
| `UNAUTHORIZED` | Not authenticated | 401 | Token expired |
| `FORBIDDEN` | No permission | 403 | Non-admin accessing admin interface |
| `NOT_FOUND` | Resource does not exist | 404 | User ID does not exist |
| `CONFLICT` | Resource conflict | 409 | Email already registered |
| `RATE_LIMITED` | Too many requests | 429 | Exceeded rate limit |
| `INTERNAL_ERROR` | Server error | 500 | Database connection failed |
| `SERVICE_UNAVAILABLE` | External service unavailable | 503 | Payment gateway timeout |

## Unified Error Type

```typescript
class AppError extends Error {
  constructor(
    public readonly code: string,
    message: string,
    public readonly statusCode: number = 500,
    public readonly isOperational: boolean = true
  ) {
    super(message);
    Object.setPrototypeOf(this, AppError.prototype);
  }
}

// Predefined factory functions
const Errors = {
  validation: (msg: string) => new AppError('VALIDATION_ERROR', msg, 400),
  unauthorized: (msg = 'Not authenticated') => new AppError('UNAUTHORIZED', msg, 401),
  forbidden: (msg = 'No permission') => new AppError('FORBIDDEN', msg, 403),
  notFound: (resource = 'Resource') => new AppError('NOT_FOUND', `${resource} does not exist`, 404),
  conflict: (msg: string) => new AppError('CONFLICT', msg, 409),
  rateLimited: (msg = 'Too many requests') => new AppError('RATE_LIMITED', msg, 429),
  internal: (msg = 'Internal server error') => new AppError('INTERNAL_ERROR', msg, 500),
  serviceUnavailable: (service: string) =>
    new AppError('SERVICE_UNAVAILABLE', `${service} service unavailable`, 503),
};
```

## Layered Error Handling Rules

### Controller Layer
- Capture AppError thrown by Service layer, convert to unified response format
- For non-AppError exceptions, uniformly wrap as 500 INTERNAL_ERROR
- Writing try-catch in Controller is prohibited, use middleware for unified handling
- Request validation errors (Zod) uniformly converted to VALIDATION_ERROR

### Service Layer
- Business logic errors must throw AppError
- Error messages must be human-readable (for user display)
- Error codes must be machine-readable (frontend branches based on code)
- External service calls must be try-catch, timeout fallback

### Repository Layer
- Database errors converted to AppError (do not expose SQL details)
- Unique constraint conflict → `CONFLICT`
- Foreign key constraint failure → `VALIDATION_ERROR`
- Connection timeout → `SERVICE_UNAVAILABLE`

### Adapter Layer (External Services)
- All external calls must set timeout (default 3 seconds)
- Timeout → `SERVICE_UNAVAILABLE`
- Network error → `SERVICE_UNAVAILABLE` + auto-retry (max 2 times)
- External service error codes not passed through to user (must be converted)

## Error Middleware

```typescript
function errorHandler(err: Error, req: Request, res: Response, _next: NextFunction) {
  if (err instanceof AppError) {
    return res.status(err.statusCode).json({
      success: false,
      data: null,
      error: { code: err.code, message: err.message },
    });
  }

  // Unknown error: do not expose details
  logger.error('Unexpected error', { error: err.message, stack: err.stack });
  return res.status(500).json({
    success: false,
    data: null,
    error: { code: 'INTERNAL_ERROR', message: 'Internal server error' },
  });
}
```

## Error Handling Prohibitions

| Prohibited | Correct Practice |
|------------|------------------|
| `catch (e) { }` empty catch | At least `logger.error` or re-throw |
| `catch (e) { console.log(e) }` | Use structured logging `logger.error` |
| Pass through external errors to user | Convert to internal error codes and messages |
| Use strings as error codes | Use constants/enums `Errors.xxx()` |
| Write try-catch in Controller | Use middleware for unified handling |
| Expose internal information in error messages | Only return information users need to know |
