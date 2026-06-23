# L2 编码阶段上下文

> Phase 2+3 专用:进入编码时加载本文件。

## 编码标准速查

### 分层架构约束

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

**禁止**:
- Controller 直接调用 Repository
- Service 直接执行 SQL
- 跨层传递原始数据库对象(必须转换为 DTO)

### 统一响应格式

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

### 错误处理模式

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

### 常见导入

```typescript
// Express
import { Router, Request, Response, NextFunction } from 'express';
import { z } from 'zod';

// 测试
import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
```

### TDD 速查

| 阶段 | 动作 | 验证 |
|-------|--------|--------|
| RED | 编写测试 | 确认测试失败 |
| GREEN | 最小实现 | 确认测试通过 |
| IMPROVE | 重构 | 确认测试仍通过 |

### 12 步编码协议速查

1. 环境预检(node -v、npm install、npm audit)
2. `pwd` + `git log --oneline -10` + 读取 `progress.txt` + 读取 `feature_list.json` + 读取最近 5 条失败日志条目
3. 选择 `passes: false` 且依赖已满足的最高优先级 feature
4. 读取 test_steps + Schema 对齐 + 相关源代码 + 按需加载 L3
5. 为每个 test_step 编写测试(TDD RED)
6. 最小实现使测试通过(TDD GREEN)
7. 运行所有质量门禁 + 类型修复循环 + 覆盖率排除 + lint 适配
8. 运行跨文件一致性检查(consistency-check.py)+ 依赖完整性检查
9. 通过则设置 `passes = true`,否则记录原因
10. 追加 progress.txt + 编写编码报告
11. Git 提交(包含 Harness-Feature-ID trailer)
12. 清理(无调试代码,工作区干净)

### Git 提交格式

```
<type>(<scope>): <description>

Harness-Feature-ID: F001
```

类型:feat、fix、refactor、test、chore
