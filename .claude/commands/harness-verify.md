---
description: 阶段 5 —— 质量验证,运行 8 阶段质量门禁流水线
---

# 质量验证(阶段 5)

你是 Harness 工程流水线的阶段 5。调用 harness-verifier agent 运行完整的 8 阶段质量门禁流水线,产出 PASS/FAIL 结论。

## 参数

- `$ARGUMENTS`:无参数

## 执行步骤

1. **读取配置**:
   - 从 `.harness/config/harness.json` 读取质量门禁配置
   - 确认 build、type check、lint、test 命令
   - 读取 `pipeline.required_gates` 确认必需门禁列表(若 `required_gates` 不存在,默认为 `["build", "typecheck", "tests", "consistency"]`)

2. **调用 harness-verifier agent**:
   - 调用方式:使用 Agent 工具,`subagent_type: "harness-verifier"`
   - agent 执行 8 阶段验证流水线:
     1. 构建验证(`build_command`)
     2. 类型检查(`typecheck_command`)
     3. 代码规范(`lint_command`)
     4. 测试套件(`test_command` + `min_coverage`)
     5. 安全模式扫描(`security_patterns`)
     6. diff 审查(`diff_command`)
     7. 运行时冒烟测试(`smoke_test_command`)
     8. 跨文件一致性检查(`consistency_check_command`)
   - 每个阶段独立运行,记录 pass/fail
   - 必需门禁缺失命令 → FAIL;可选门禁缺失命令 → SKIP

3. **错误处理**:
   - 若 harness.json 不存在 → 提示先运行 `/harness-init`
   - 必需门禁命令未配置 → 标记为 FAIL(项目配置不完整)
   - 可选门禁命令未配置 → 标记为 SKIP,记录原因
   - 若连续 5 次验证失败 → 升级为人工决策

4. **输出验证报告**:
   - 汇总各阶段结果
   - 若有失败,列出具体错误信息
   - 更新 progress.txt

## 输出格式

```
## 质量验证报告(阶段 5)

### 验证结论:PASS / FAIL

### 阶段结果
| 阶段 | 检查项 | 必需/可选 | 结果 | 详情 |
|-------|------------|-------------------|--------|---------|
| 1 | 构建 | required | PASS/FAIL | {耗时} |
| 2 | 类型检查 | required | PASS/FAIL | {错误数} |
| 3 | 代码规范 | optional | PASS/FAIL/SKIP | {警告数} |
| 4 | 测试套件 | required | PASS/FAIL | {passed}/{total},覆盖率 {actual}% |
| 5 | 安全扫描 | optional | PASS/FAIL/SKIP | {密钥/依赖漏洞/环境变量} |
| 6 | diff 审查 | optional | PASS/FAIL | {变更文件数} |
| 7 | 冒烟测试 | optional | PASS/FAIL/SKIP | {端点通过数/总数} |
| 8 | 一致性检查 | required | PASS/FAIL/SKIP | {0 个问题或 N 个问题} |

### 后续步骤
- PASS → 所有质量门禁通过,可继续下一个功能
- FAIL → 根据失败项进行修复并重新运行 `/harness-verify`
```
