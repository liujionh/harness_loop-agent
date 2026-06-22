# L3 Deep Context: Testing Strategy and Patterns

> Load on demand: Read when feature involves complex test scenarios or >5 files.

## Test Layering

- Unit tests 70% / Integration tests 20% / E2E tests 10%
- Coverage threshold: branches/functions/lines/statements all ≥ 80%

## Jest Configuration

```typescript
// jest.config.ts
export default {
  preset: 'ts-jest',
  testEnvironment: 'node',
  roots: ['<rootDir>/tests'],
  testMatch: ['**/*.test.ts'],
  collectCoverageFrom: ['src/**/*.ts', '!src/**/*.d.ts', '!src/**/index.ts'],
  coverageThreshold: { global: { branches: 80, functions: 80, lines: 80, statements: 80 } },
};
```

## Test Organization

```
tests/
├── unit/          # Unit tests (services/utils)
├── integration/   # Integration tests (routes/API)
└── helpers/       # fixtures.ts + builders.ts + mocks.ts
```

## Naming Conventions

```typescript
describe('UserService', () => {
  describe('createUser', () => {
    it('should create user when input is valid');
    it('should throw VALIDATION_ERROR when email is invalid');
  });
});
```

## Builder Pattern

```typescript
function createUserBuilder(overrides?: Partial<User>): User {
  return { id: 'usr_default', name: 'Test User', email: 'test@example.com', ...overrides };
}
```

## Mock Principles

- Only mock external boundaries (databases, HTTP), don't mock object under test
- `afterEach(() => jest.clearAllMocks());`

## Exception Path Template

```typescript
it('should handle database connection failure', async () => {
  mockRepo.findById.mockRejectedValue(new Error('Connection refused'));
  await expect(service.getUser('usr_123')).rejects.toThrow('INTERNAL_ERROR');
});
```

## Integration Test Template

```typescript
const response = await request(app).post('/api/v1/users').send(validUserInput).expect(201);
expect(response.body.success).toBe(true);
expect(response.body.data.password).toBeUndefined();
```
