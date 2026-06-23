# L3 深度上下文:测试策略与模式

> 按需加载:当 feature 涉及复杂测试场景或 >5 个文件时读取。

## 测试分层

- 单元测试 70% / 集成测试 20% / E2E 测试 10%
- 覆盖率阈值:branches/functions/lines/statements 均 ≥ 80%

## Jest 配置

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

## 测试组织

```
tests/
├── unit/          # 单元测试(services/utils)
├── integration/   # 集成测试(routes/API)
└── helpers/       # fixtures.ts + builders.ts + mocks.ts
```

## 命名约定

```typescript
describe('UserService', () => {
  describe('createUser', () => {
    it('should create user when input is valid');
    it('should throw VALIDATION_ERROR when email is invalid');
  });
});
```

## Builder 模式

```typescript
function createUserBuilder(overrides?: Partial<User>): User {
  return { id: 'usr_default', name: 'Test User', email: 'test@example.com', ...overrides };
}
```

## Mock 原则

- 只 mock 外部边界(数据库、HTTP),不要 mock 被测对象
- `afterEach(() => jest.clearAllMocks());`

## 异常路径模板

```typescript
it('should handle database connection failure', async () => {
  mockRepo.findById.mockRejectedValue(new Error('Connection refused'));
  await expect(service.getUser('usr_123')).rejects.toThrow('INTERNAL_ERROR');
});
```

## 集成测试模板

```typescript
const response = await request(app).post('/api/v1/users').send(validUserInput).expect(201);
expect(response.body.success).toBe(true);
expect(response.body.data.password).toBeUndefined();
```
