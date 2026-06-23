# 错误处理规则

> 统一错误处理是系统可靠性的基石。以下规则为机械化强制执行。

## 错误分类

| 类别 | 含义 | HTTP 状态码 | 示例 |
|----------|---------|------------------|---------|
| `VALIDATION_ERROR` | 用户输入无效 | 400 | 邮箱格式不正确 |
| `UNAUTHORIZED` | 未认证 | 401 | 令牌已过期 |
| `FORBIDDEN` | 无权限 | 403 | 非管理员访问管理界面 |
| `NOT_FOUND` | 资源不存在 | 404 | 用户 ID 不存在 |
| `CONFLICT` | 资源冲突 | 409 | 邮箱已被注册 |
| `RATE_LIMITED` | 请求过多 | 429 | 超出速率限制 |
| `INTERNAL_ERROR` | 服务器错误 | 500 | 数据库连接失败 |
| `SERVICE_UNAVAILABLE` | 外部服务不可用 | 503 | 支付网关超时 |

## 统一错误类型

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

// 预定义工厂函数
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

## 分层错误处理规则

### Controller 层
- 捕获 Service 层抛出的 AppError,转换为统一响应格式
- 非 AppError 异常统一包装为 500 INTERNAL_ERROR
- 禁止在 Controller 中编写 try-catch,改用中间件统一处理
- 请求校验错误(Zod)统一转换为 VALIDATION_ERROR

### Service 层
- 业务逻辑错误必须抛出 AppError
- 错误消息必须人类可读(用于向用户展示)
- 错误码必须机器可读(前端基于 code 分支)
- 外部服务调用必须 try-catch,并设置超时兜底

### Repository 层
- 数据库错误转换为 AppError(不要暴露 SQL 细节)
- 唯一约束冲突 → `CONFLICT`
- 外键约束失败 → `VALIDATION_ERROR`
- 连接超时 → `SERVICE_UNAVAILABLE`

### Adapter 层(外部服务)
- 所有外部调用必须设置超时(默认 3 秒)
- 超时 → `SERVICE_UNAVAILABLE`
- 网络错误 → `SERVICE_UNAVAILABLE` + 自动重试(最多 2 次)
- 外部服务错误码不得透传给用户(必须转换)

## 错误中间件

```typescript
function errorHandler(err: Error, req: Request, res: Response, _next: NextFunction) {
  if (err instanceof AppError) {
    return res.status(err.statusCode).json({
      success: false,
      data: null,
      error: { code: err.code, message: err.message },
    });
  }

  // 未知错误:不暴露细节
  logger.error('Unexpected error', { error: err.message, stack: err.stack });
  return res.status(500).json({
    success: false,
    data: null,
    error: { code: 'INTERNAL_ERROR', message: 'Internal server error' },
  });
}
```

## 错误处理禁止事项

| 禁止 | 正确做法 |
|------------|------------------|
| `catch (e) { }` 空 catch | 至少 `logger.error` 或重新抛出 |
| `catch (e) { console.log(e) }` | 使用结构化日志 `logger.error` |
| 将外部错误透传给用户 | 转换为内部错误码和错误消息 |
| 使用字符串作为错误码 | 使用常量/枚举 `Errors.xxx()` |
| 在 Controller 中编写 try-catch | 使用中间件统一处理 |
| 在错误消息中暴露内部信息 | 只返回用户需要知道的信息 |
