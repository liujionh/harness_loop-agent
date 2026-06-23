---
name: harness-coding
description: 编码技能 — harness-coder Agent 编码阶段的标准操作规程
origin: harness
---

# 编码技能(harness-coding)

> 本技能为 harness-coder Agent 提供编码阶段的标准操作规程。

## 适用阶段

流水线阶段 2+3:自动规划 + 编码实现

## 分层编码规范

遵循分层架构,自顶向下实现:

```
Controller → Service → Domain → Repository → Adapter
   请求层        业务层       领域层       数据层       适配器层
```

### Controller(请求层)
- 只做参数校验(zod/joi)并调用 Service
- 不允许包含业务逻辑
- 统一的错误处理中间件
- 返回统一封装格式

### Service(业务层)
- 处理核心业务逻辑
- 通过 Repository 接口访问数据
- 编排多个 Domain 对象
- 事务边界管理

### Domain(领域层)
- 纯业务实体,无 I/O 依赖
- 包含业务规则与校验逻辑
- 不依赖任何外部框架

### Repository(数据层)
- 定义数据访问接口
- 封装存储细节(数据库/API/文件)
- 返回 Domain 对象,而非原始数据

### Adapter(适配器层)
- 外部服务调用封装
- 超时与降级策略
- 响应格式转换

## 变更驱动测试原则

> 测试被改动的接口。测试应聚焦于真正变更的 API 行为,而非无关路径。

- 每个 test_step 对应一个测试用例
- 测试命名格式:`should {期望行为} when {条件}`
- 测试验证具体行为(输入 → 输出),而非实现细节
- 禁止空断言(`expect(true).toBe(true)`)

## TDD 实践指南(12 步协议)

> 注:本技能为基础协议速查。v1.1/v1.2 增强步骤(Step 0 环境预检、Steps 6a-6e 门禁增强)详见 harness-coder Agent 定义。

### Steps 1-3:定位与规划

1. **定位与记忆注入**:
   - `pwd` + `git log --oneline -10` + 读取 `progress.txt` + 读取 `feature_list.json`
   - 读取 `.harness/failure-log.jsonl` 的最近 5 条记录(文件不存在则跳过),提取与当前功能/阶段相关的失败教训
   - 将上一次 progress.txt 记录中的 commit SHA 与 `git log -1 --format=%H` 对比,若不一致则提示用户确认还原点
2. **选择任务**:选择 `passes: false` 且所有 `depends_on` 均已满足的最高优先级功能
3. **读取上下文**:
   - 若功能涉及 >5 个文件:使用 Agent 工具委托 explore 子 Agent 进行代码搜索,要求返回尽可能详尽的摘要(文件清单 + 关键接口 + 现有模式总结)
   - 若 ≤5 个文件:直接读取相关源码
   - 按需加载 L3 深度上下文

### Step 3b:Sprint 契约(完成定义)

在编写任何代码之前,显式写下"完成"的定义——书面记录完成条件比任何提示词调整更能防止范围漂移。

1. **读取 test_steps**:将功能的每个 test_step 转化为可机械化验证的通过条件
2. **编写完成契约**:在 coding_report.md 顶部写入:
   ```
   ## Done Contract (Definition of Done)
   - Feature: F{ID} — {name}
   - Completion conditions:
     1. [test_step_1 的通过条件]
     2. [test_step_2 的通过条件]
     ...
   - Quality gate standards: build=0, typecheck=0, lint=0, test=0, coverage≥80%, security=0
   ```
3. **与 Reviewer 协商**:完成契约是编码者与评审者之间的契约。评审以此为准绳,不做超出范围的评判

**为何需要此步骤**:防止编码过程中需求范围漂移,确保编码者与评审者对"完成"有一致理解。

### Step 4:TDD RED(编写失败测试)

- 为每个 test_step 编写测试用例
- 运行测试,确认全部失败
- 若未全部失败,则测试编写有误

### Step 5:TDD GREEN(最小实现)

- 编写最小代码使测试通过
- 不做超出需求范围的过度实现
- 严格遵守 coding-invariants.md 中的硬约束
- 优先使用标准库和经过广泛验证的包

### Steps 6-7:验证与状态更新

6. **本地验证**:按顺序运行 harness.json 中定义的所有质量门禁
7. **更新状态**:若通过则置 `passes = true`,否则记录失败原因(只修改 passes 和 notes)

### Step 8:记录进度

- 追加写入 `.harness/progress.txt`(包括:哪些有效 / 哪些无效 / 改动文件 / 测试 / 下一步)
- 将编码报告写入 `.harness/changes/{name}-{date}/coding/coding_report.md`

### Step 9:Git 提交

- 约定式提交格式:`feat(scope): 简要描述`
- 必须包含 trailer:`Harness-Feature-ID: F{ID}`
- 对重要决策添加 `Constraint:`/`Rejected:`/`Directive:` trailer

### Step 10:清理状态

- 确认无 console.log、无 TODO、无调试代码
- 确认 git 工作区干净
- 为下一个会话留下可恢复的状态

## 代码风格要求

### 命名规范
- 文件名:kebab-case(`user-service.ts`)
- 类名:PascalCase(`UserService`)
- 函数/变量:camelCase(`findUserById`)
- 常量:UPPER_SNAKE_CASE(`MAX_RETRY_COUNT`)
- 接口:PascalCase + 可选 I 前缀(`IUserRepository` 或 `UserRepository`)

### 导入顺序
1. Node.js 内置模块
2. 第三方包
3. 项目内部模块
4. 类型导入(`import type`)

### 错误处理模式
```typescript
// 统一错误类型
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

// Service 层抛出业务错误
if (!user) {
  throw new AppError('USER_NOT_FOUND', 'User not found', 404);
}

// Controller 层通过中间件统一捕获
```

### 不可变模式
- 使用 `const` 声明,禁止 `var`
- 对象更新使用展开运算符:`{ ...original, field: newValue }`
- 数组更新使用 `map`/`filter`/`reduce`,而非 `push`/`splice`
- 使用 `Readonly<T>` 和 `ReadonlyArray<T>` 约束

## 质量自检清单

完成编码前,逐项确认:

- [ ] 所有 test_steps 都有对应测试
- [ ] 所有测试通过
- [ ] 覆盖率 ≥ 80%
- [ ] 无 console.log / debugger
- [ ] 无 TODO 注释
- [ ] 无硬编码密钥或魔法值
- [ ] 函数体 ≤ 50 行
- [ ] 嵌套 ≤ 4 层
- [ ] 遵循分层架构约束
- [ ] API 响应使用统一封装格式

## 常见反模式(禁止)

1. **胖 Controller** — 在路由处理器中编写业务逻辑
2. **贫血模型** — Domain 对象只有 getter/setter,无行为
3. **跨层直接依赖** — Controller 直接调用 Repository
4. **基本类型偏执** — 到处传字符串/数字而不用值对象
5. **静默吞错** — 空 catch 块或只记日志不处理
6. **过度抽象** — 只有一个实现却定义接口
