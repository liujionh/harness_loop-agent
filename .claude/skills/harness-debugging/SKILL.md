---
name: harness-debugging
description: 调试技能 — 为 Agent 提供系统化的问题定位与修复流程
origin: harness
---

# 调试技能(harness-debugging)

## 适用场景

- 质量门禁失败(build/typecheck/lint/test 错误)
- 测试用例失败
- 运行时错误或异常行为
- Agent 实现结果与预期不符

## 5 步调试协议

### Step 1:确认问题

**目标**:准确描述"什么行为是错的"

```
1. 阅读完整错误信息(不要只看第一行)
2. 确认错误的准确位置(文件:行号)
3. 确认错误类型:
   - 编译错误 → 类型不匹配、缺失导入、语法错误
   - 测试失败 → 断言不匹配、Mock 配置错误、异步问题
   - 运行时错误 → 空指针、越界、权限问题
   - 逻辑错误 → 输出与预期不符但无报错
4. 记录:期望行为 vs 实际行为
```

### Step 2:最小化复现

**目标**:找到最小触发条件

```
1. 确认复现步骤是否稳定(每次都出现?偶发?)
2. 移除无关代码,找到最小触发场景
3. 对比:出现前改动了哪些代码?(git diff)
4. 若测试失败:单独运行该测试 `npx jest path/to/test -t "test name"`
```

### Step 3:分析根因

**目标**:找到"为什么错了"

```
方法 A — 二分查找(最有效):
  1. 注释掉一半代码
  2. 问题仍存在 → 问题在剩余一半
  3. 问题消失 → 问题在被注释的一半
  4. 重复,直到定位到具体行

方法 B — 日志追踪:
  1. 在关键路径插入 logger.info 输出变量值
  2. 追踪数据流:输入 → 处理 → 输出
  3. 找到数据首次"出错"的位置

方法 C — 假设验证:
  1. 列出 3 个最可能的根因假设
  2. 为每个假设设计验证实验
  3. 从最高概率到最低概率依次验证
  4. 通过排除法缩小范围
```

### Step 4:最小修复

**目标**:只改必须改的,绝不多改

```
1. 只修改导致问题的那一处
2. 禁止"顺手重构"——修复与重构是两个独立操作
3. 修复后立即运行失败测试以确认通过
4. 运行完整测试套件确认无回归
```

### Step 5:验证与记录

**目标**:确保修复有效且不引入新问题

```
1. 运行完整质量门禁(build + typecheck + lint + test)
2. 检查覆盖率未下降
3. 记录到 progress.txt:
   - 问题:一句话描述
   - 根因:为何发生
   - 修复:做了什么
   - 教训:今后如何避免
```

## 常见错误速查

### TypeScript 编译错误

| 错误 | 常见原因 | 快速修复 |
|------|---------|---------|
| `Cannot find module 'xxx'` | 包未安装或缺失 @types | `npm install xxx @types/xxx` |
| `Type 'X' is not assignable to type 'Y'` | 类型不匹配 | 检查接口定义,添加类型断言或修正类型 |
| `Property 'xxx' does not exist on type 'Y'` | 缺失属性定义 | 检查接口定义,扩展类型 |
| `Cannot find name 'xxx'` | 缺失导入 | 添加 `import` 语句 |

### Jest 测试错误

| 错误 | 常见原因 | 快速修复 |
|------|---------|---------|
| `expected received` | 实际值与预期不符 | 用 `console.log` 输出实际值进行对比 |
| `TypeError: xxx is not a function` | Mock 未正确配置 | 检查 `jest.fn()` 或 `jest.mock()` |
| `Cannot read property of undefined` | 异步数据未 await | 添加 `await` 或 `resolves` |
| `Timeout - Async callback not invoked` | 测试超时 | 检查 Promise 是否 resolve |
| `Jest did not exit one second after the test` | 未清理的定时器/连接 | 添加 `afterEach` 清理 |

### Express 运行时错误

| 错误 | 常见原因 | 快速修复 |
|------|---------|---------|
| `Cannot read property of undefined` | 请求体未解析 | 检查 `express.json()` 中间件 |
| `Cannot set headers after they are sent` | 多次调用 res.send | 确保每个请求只发送一次响应 |
| `ECONNREFUSED` | 外部服务未启动 | 检查服务地址和端口 |
| `UnhandledPromiseRejection` | 缺少异步错误处理 | 添加 try-catch 或 `.catch()` |

## 调试纪律

1. **不要猜测**:先复现,再分析,最后修复
2. **不要一次改多处**:一次只改一处,验证后再改下一处
3. **不要跳过测试**:修复后必须运行测试确认
4. **不要过度修复**:只修 bug,不做额外重构
5. **记录教训**:每个 bug 的根因和修复方案都应记入 progress.txt
