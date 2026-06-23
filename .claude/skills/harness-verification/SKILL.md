---
name: harness-verification
description: Harness 验证技能 — 8 阶段质量门禁流水线执行协议
origin: harness
---

# 验证技能

## 适用场景
- 编码完成后验证功能是否满足 test_steps
- 评审通过后执行完整质量门禁流水线
- 任何时候需要确认代码质量

## 8 阶段验证流水线

### 阶段 1:构建验证(必需)
```bash
# 从 .harness/config/harness.json 读取 build_command
npm run build
# 通过条件:exit code = 0
```

### 阶段 2:类型检查(必需)
```bash
# 从 harness.json 读取 typecheck_command
npx tsc --noEmit
# 通过条件:exit code = 0
```

### 阶段 3:代码规范(可选)
```bash
# 从 harness.json 读取 lint_command
npm run lint
# 通过条件:exit code = 0
# 命令不存在时可 SKIP
```

### 阶段 4:测试套件(必需)
```bash
# 从 harness.json 读取 test_command
npm test -- --coverage
# 通过条件:全部通过 + 覆盖率 ≥ min_coverage(默认 80%)
```

### 阶段 5:安全扫描(可选)
```bash
# 阶段 5a:敏感信息模式扫描
python .claude/hooks/security-scan.py
# 通过条件:exit code = 0

# 阶段 5b:依赖安全审计
npm audit --audit-level=high
# 通过条件:exit code = 0

# 阶段 5c:环境变量泄露检查
# 在 src/ 中搜索硬编码的 process.env 引用
```

### 阶段 6:Diff 审查(可选)
```bash
python .claude/hooks/diff-stat.py
# 通过条件:只有预期的文件被改动
```

### 阶段 7:运行时冒烟测试(可选)
```bash
python .claude/hooks/smoke-test.py
# 启动 dev 服务器 → 调用 health/register/login/CRUD → 验证 401
# 纯前端项目可 SKIP
```

### 阶段 8:跨文件一致性检查(必需)
```bash
python .claude/hooks/consistency-check.py
# 检查 7 类跨文件问题:导入路径/模型字段名/构造函数参数/类型导入/Props/依赖声明/路由参数
# 通过条件:零 CRITICAL/HIGH 问题
```

## SKIP 规则

- **必需门禁**(阶段 1/2/4/8)缺失命令 → **FAIL**(项目配置不完整)
- **可选门禁**(阶段 3/5/6/7)缺失命令 → **SKIP**(记录原因)
- 必需/可选的区分规则从 `pipeline.required_gates` 读取,默认为 `[build, typecheck, tests, consistency]`

## 输出格式

```markdown
# Verification Report

**Date**: {YYYY-MM-DD} | **Feature**: F{ID}

## Overall Result: PASS | FAIL

## Phase Results
| Phase | Required/Optional | Status | Details |
|-------|-------------------|--------|---------|
| Build | required | ✅/❌ | ... |
| Type Check | required | ✅/❌ | ... |
| Code Standards | optional | ✅/❌/⏭ | ... |
| Test Suite | required | ✅/❌ | ... |
| Security Scan | optional | ✅/❌/⏭ | ... |
| Diff Review | optional | ✅/❌ | ... |
| Smoke Test | optional | ✅/❌/⏭ | ... |
| Consistency Check | required | ✅/❌ | ... |

## Confidence: HIGH | MEDIUM | LOW
```

## 关键原则

1. **机械化判定**:所有门禁以 exit code 或脚本输出判定,零主观判断
2. **短路失败**:任一阶段失败立即停止后续阶段,返回编码修复
3. **不修改代码**:验证器只报告,不修复
4. **命令可配置**:所有命令从 harness.json 读取,非硬编码
5. **必需 vs 可选**:必需缺失 = FAIL,可选缺失 = SKIP
6. **failure-log 强制写入**:任何 FAIL 或意外 SKIP 都必须追加到 `.harness/failure-log.jsonl`

## 门禁失败处理

| 失败阶段 | 处理方式 |
|---------|---------|
| Build | 返回编码阶段修复编译错误 |
| TypeCheck | 返回编码阶段修复类型错误 |
| Lint | 返回编码阶段修复代码风格 |
| Tests | 返回编码阶段修复或补充测试 |
| Security | 返回编码阶段移除敏感信息 |
| Diff | 检查是否改动了非预期文件 |
| Smoke | 返回编码阶段修复运行时问题 |
| Consistency | 返回编码阶段修复跨文件不一致 |
