# L2 Coding Phase Context

> Phase 2+3 specific: Load this file when entering coding.

## Coding Standards Quick Reference

### Layered Architecture Constraints

```
Controller (Request Layer)
  ↓ Only call Service
Service (Business Layer)
  ↓ Only through Repository interface
Repository (Data Layer)
  ↓ Only return Domain objects
Adapter (Adapter Layer)
  ← External service encapsulation
```

**Forbidden**:
- Controller directly calls Repository
- Service directly executes SQL
- Cross-layer passing raw database objects (must convert to DTO)

### Unified Response Format

```typescript
interface ApiResponse<T> {
  success: boolean;
  data: T | null;
  error: string | null;
  meta?: {
    total: number;
    page: number;
    limit: number;
  };
}
```

### Error Handling Pattern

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
```

### Common Imports

```typescript
// Express
import { Router, Request, Response, NextFunction } from 'express';
import { z } from 'zod';

// Testing
import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
```

### TDD Quick Reference

| Phase | Action | Verify |
|-------|--------|--------|
| RED | Write test | Confirm test fails |
| GREEN | Minimal implementation | Confirm test passes |
| IMPROVE | Refactor | Confirm test still passes |

### 12-Step Coding Protocol Quick Reference

1. Environment precheck (node -v, npm install, npm audit)
2. `pwd` + `git log --oneline -10` + read `progress.txt` + read `feature_list.json` + read last 5 failure-log entries
3. Select highest priority feature with `passes: false` and dependencies satisfied
4. Read test_steps + Schema alignment + relevant source code + load L3 on demand
5. Write test for each test_step (TDD RED)
6. Minimal implementation to pass tests (TDD GREEN)
7. Run all quality gates + type fix loop + coverage exclusion + lint adaptation
8. Run cross-file consistency check (consistency-check.py) + dependency integrity check
9. If pass, set `passes = true`, otherwise record reason
10. Append progress.txt + write coding report
11. Git commit (including Harness-Feature-ID trailer)
12. Cleanup (no debug code, working tree clean)

### Git Commit Format

```
<type>(<scope>): <description>

Harness-Feature-ID: F001
```

Types: feat, fix, refactor, test, chore
