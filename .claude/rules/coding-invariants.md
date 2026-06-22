# Coding Iron Rules

> The following constraints are mechanically enforced hard rules — constraints that cannot be mechanically enforced will cause agents to gradually deviate.

## Type Constraints
- Price fields must use `number` type, unit in cents (integer), floating point prohibited for price calculations. ORM layer may accept numeric values from database, but Service layer must ensure conversion to integer cents
- Time fields uniformly use ISO 8601 string format (`YYYY-MM-DDTHH:mm:ss.sssZ`)
- ID fields uniformly use `string` type. If ORM/database generates numeric IDs, Repository layer is responsible for converting to string
- Boolean fields use `boolean` type at application layer. ORM/database layer may use 0/1 mapping, but Repository layer must convert to boolean

## Interface Constraints
- All API responses use unified envelope format: `{ success: boolean, data: T | null, error: string | null, meta?: { total, page, limit } }`
- Paginated interfaces must include `{ total, page, limit }` metadata
- External service calls must set timeout (default 3 seconds) and fallback mechanism
- Error responses must include machine-readable error codes and human-readable error messages

## Security Constraints
- Logging sensitive fields (password, token, key, secret) is prohibited
- Hardcoding keys, passwords, or tokens in source code is prohibited
- All user input must be validated (using validation libraries like zod/joi)
- SQL queries must be parameterized (string concatenation prohibited)

## Test Constraints
- Each test_step must have a corresponding test case
- Test coverage ≥ 80%
- Empty assertions prohibited (`expect(true).toBe(true)` and other meaningless assertions)
- Tests must verify specific behaviors, not implementation details
- Follow "change-driven testing": test the interface that was changed

## Architecture Constraints
- Controller layer only does parameter validation and calls Service, no business logic
- Service layer handles business logic, accesses data through Repository
- Cross-layer calls must go through interfaces, no direct dependency on implementation classes
- Passing raw database objects between layers is prohibited (must convert to DTO)

## Code Style Constraints
- Function body not exceeding 50 lines
- File not exceeding 800 lines
- Nesting not exceeding 4 levels (use early return to reduce)
- console.log usage prohibited (use structured logging instead)
- Prefer const, unnecessary let prohibited, var prohibited
