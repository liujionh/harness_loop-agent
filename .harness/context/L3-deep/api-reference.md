# L3 深度上下文:API 设计参考

> 按需加载:当 feature 涉及 API 接口设计或 >5 个文件时读取。

## RESTful API 设计标准

### URL 设计

```
GET    /api/v1/resources          # 列表(支持分页、过滤、排序)
GET    /api/v1/resources/:id      # 详情
POST   /api/v1/resources          # 创建
PUT    /api/v1/resources/:id      # 全量更新
PATCH  /api/v1/resources/:id      # 部分更新
DELETE /api/v1/resources/:id      # 删除
```

### 统一响应封装

```typescript
// 成功响应
{
  "success": true,
  "data": { ... },
  "error": null
}

// 分页响应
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

// 错误响应
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid email format"
  }
}
```

### HTTP 状态码使用

| 状态码 | 含义 | 使用场景 |
|-------------|---------|----------------|
| 200 | OK | GET 成功,PUT/PATCH 成功 |
| 201 | Created | POST 创建成功 |
| 204 | No Content | DELETE 成功 |
| 400 | Bad Request | 参数校验失败 |
| 401 | Unauthorized | 未认证 |
| 403 | Forbidden | 无权限 |
| 404 | Not Found | 资源不存在 |
| 409 | Conflict | 资源冲突(如唯一约束) |
| 422 | Unprocessable Entity | 语义错误 |
| 500 | Internal Server Error | 服务器错误 |

### 查询参数约定

```
# 分页
?page=1&limit=20

# 排序
?sort=created_at&order=desc

# 过滤
?status=active&role=admin

# 字段选择
?fields=id,name,email

# 搜索
?q=keyword
```

### 请求校验 Schema

```typescript
import { z } from 'zod';

const createUserSchema = z.object({
  name: z.string().min(1).max(100),
  email: z.string().email(),
  password: z.string().min(8).max(128),
});

type CreateUserInput = z.infer<typeof createUserSchema>;

// 在 Controller 中使用
function validate<T>(schema: z.ZodSchema<T>, data: unknown): T {
  return schema.parse(data);
}
```

### 错误码设计

```typescript
// 机器可读的错误码
const ErrorCodes = {
  // 通用
  VALIDATION_ERROR: 'VALIDATION_ERROR',
  NOT_FOUND: 'NOT_FOUND',
  CONFLICT: 'CONFLICT',
  INTERNAL_ERROR: 'INTERNAL_ERROR',

  // 认证
  UNAUTHORIZED: 'UNAUTHORIZED',
  TOKEN_EXPIRED: 'TOKEN_EXPIRED',
  INVALID_TOKEN: 'INVALID_TOKEN',

  // 业务
  USER_NOT_FOUND: 'USER_NOT_FOUND',
  EMAIL_ALREADY_EXISTS: 'EMAIL_ALREADY_EXISTS',
  INVALID_CREDENTIALS: 'INVALID_CREDENTIALS',
} as const;
```

### 中间件栈

```typescript
const app = express();

app.use(express.json());                    // JSON 解析
app.use(cors());                            // CORS
app.use(rateLimit({ windowMs: 60000, max: 100 })); // 限流
app.use(requestLogger());                   // 请求日志
app.use('/api/v1', router);                 // 路由
app.use(errorHandler());                    // 统一错误处理
```
