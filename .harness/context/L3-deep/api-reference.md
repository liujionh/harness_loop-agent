# L3 Deep Context: API Design Reference

> Load on demand: Read when feature involves API interface design or >5 files.

## RESTful API Design Standards

### URL Design

```
GET    /api/v1/resources          # List (supports pagination, filtering, sorting)
GET    /api/v1/resources/:id      # Detail
POST   /api/v1/resources          # Create
PUT    /api/v1/resources/:id      # Full update
PATCH  /api/v1/resources/:id      # Partial update
DELETE /api/v1/resources/:id      # Delete
```

### Unified Response Envelope

```typescript
// Success response
{
  "success": true,
  "data": { ... },
  "error": null
}

// Pagination response
{
  "success": true,
  "data": [ ... ],
  "error": null,
  "meta": {
    "total": 100,
    "page": 1,
    "limit": 20
  }
}

// Error response
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid email format"
  }
}
```

### HTTP Status Code Usage

| Status Code | Meaning | Usage Scenario |
|-------------|---------|----------------|
| 200 | OK | GET success, PUT/PATCH success |
| 201 | Created | POST create success |
| 204 | No Content | DELETE success |
| 400 | Bad Request | Parameter validation failure |
| 401 | Unauthorized | Not authenticated |
| 403 | Forbidden | No permission |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Resource conflict (e.g., unique constraint) |
| 422 | Unprocessable Entity | Semantic error |
| 500 | Internal Server Error | Server error |

### Query Parameter Conventions

```
# Pagination
?page=1&limit=20

# Sorting
?sort=created_at&order=desc

# Filtering
?status=active&role=admin

# Field selection
?fields=id,name,email

# Search
?q=keyword
```

### Request Validation Schema

```typescript
import { z } from 'zod';

const createUserSchema = z.object({
  name: z.string().min(1).max(100),
  email: z.string().email(),
  password: z.string().min(8).max(128),
});

type CreateUserInput = z.infer<typeof createUserSchema>;

// Use in Controller
function validate<T>(schema: z.ZodSchema<T>, data: unknown): T {
  return schema.parse(data);
}
```

### Error Code Design

```typescript
// Machine-readable error codes
const ErrorCodes = {
  // General
  VALIDATION_ERROR: 'VALIDATION_ERROR',
  NOT_FOUND: 'NOT_FOUND',
  CONFLICT: 'CONFLICT',
  INTERNAL_ERROR: 'INTERNAL_ERROR',

  // Authentication
  UNAUTHORIZED: 'UNAUTHORIZED',
  TOKEN_EXPIRED: 'TOKEN_EXPIRED',
  INVALID_TOKEN: 'INVALID_TOKEN',

  // Business
  USER_NOT_FOUND: 'USER_NOT_FOUND',
  EMAIL_ALREADY_EXISTS: 'EMAIL_ALREADY_EXISTS',
  INVALID_CREDENTIALS: 'INVALID_CREDENTIALS',
} as const;
```

### Middleware Stack

```typescript
const app = express();

app.use(express.json());                    // JSON parsing
app.use(cors());                            // CORS
app.use(rateLimit({ windowMs: 60000, max: 100 })); // Rate limiting
app.use(requestLogger());                   // Request logging
app.use('/api/v1', router);                 // Routing
app.use(errorHandler());                    // Unified error handling
```
