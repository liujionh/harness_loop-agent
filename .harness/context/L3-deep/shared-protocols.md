# 共享协议(L3-deep)

> 所有 Agent 共享的格式、命令和流程定义。Agent 定义使用 `→ see shared-protocols` 来引用本文件。

---

## 1. 质量门禁命令

从 `.harness/config/harness.json` 中的 `quality_gates` 段读取,而非硬编码。标准顺序:

| # | 门禁 | required/optional | 命令键 |
|---|------|-------------------|-------------|
| 1 | Build | required | `build_command` |
| 2 | TypeCheck | required | `typecheck_command` |
| 3 | Lint | optional | `lint_command` |
| 4 | Tests | required | `test_command`(含 `min_coverage` 检查) |
| 5 | Security | optional | `security_scan_command` |
| 6 | Diff | optional | `diff_command` |
| 7 | Smoke Test | optional | `smoke_test_command` |
| 8 | Consistency | required | `consistency_check_command` |

required 门禁缺少命令 → **FAIL**(项目配置不完整)。
optional 门禁缺少命令 → **SKIP**(记录原因,不阻断)。

## 2. 失败日志格式

文件:`.harness/failure-log.jsonl`(只追加的 JSONL)

```json
{"ts":"2026-05-22T10:00:00Z","stage":"code|review|verify|autopilot|owner","feature":"F001","gate":"build","severity":"FAIL","detail":"Specific reason","suggestion":"Fix suggestion"}
```

所有 Agent 在步骤 1(记忆输入)中读取最近 N 条(默认 5,可通过 `failure-log-manager.py --tail N` 调整)。
文件不存在则跳过,不报错。

## 3. Git 提交格式

```
<type>(<scope>): <description>

Harness-Feature-ID: F{ID}
```

类型:feat、fix、refactor、test、chore、perf、ci、docs。

可选 trailer(用于记录重要决策):
- `Constraint:` 活动约束
- `Rejected:` 被否决的方案及原因
- `Directive:` 对未来修改者的警告
- `Confidence:` high | medium | low
- `Scope-risk:` narrow | moderate | broad

## 4. Progress.txt 格式

只追加文本,按会话添加:

```
=== Session {YYYY-MM-DD} #{number} ({Agent name}) ===
Target: F{ID} - {feature name}
- What worked: {effective methods}
- What didn't: {failures}
- Files changed: {file list}
- Tests: {N/M passed}, coverage {X%}
- Next: {next step suggestion}
```

## 5. 变更目录命名

`.harness/changes/{type}-{feature_id}-{YYYYMMDD}/`

- `type`:analysis / coding / review / verification
- `feature_id`:小写 kebab-case(F001 → f001)
- 内部子目录:analysis/ coding/ review/ verification/

## 6. 评审报告格式

以 `# Review Report` 开头,以 `**Recommendation**: APPROVED / NEEDS_CHANGES` 结尾。

问题项格式:
```
### [CRITICAL|HIGH|MEDIUM|LOW] {问题描述}
- **File**: src/path.ts:行号
- **Problem**: 具体描述
- **Fix**: 修复建议
- **Reason**: 为什么这是个问题
```

## 7. 验证报告格式

8 阶段表格 + 失败详情 + 置信度(HIGH/MEDIUM/LOW)。

## 8. 守门器评估格式

以 `# Entry Evaluation — G{1-5}: {name}` 开头,包含决策(PASS/FAIL/REWORK)、置信度、验证轮次、评估依据。

## 9. 一致性检查 7 种问题类型

| # | 类型 | 严重级别 |
|---|------|----------|
| 1 | IMPORT_PATH_INVALID | HIGH |
| 2 | MODEL_FIELD_MISMATCH | CRITICAL |
| 3 | CONSTRUCTOR_ARG_MISMATCH | CRITICAL |
| 4 | TYPE_IMPORT_PATH_INVALID | HIGH |
| 5 | PROPS_TYPE_MISMATCH | MEDIUM |
| 6 | MISSING_DEPENDENCY | MEDIUM |
| 7 | ROUTE_PARAM_TYPE_MISMATCH | HIGH |

## 10. 上下文窗口纪律

- 填充率 < 40%(质量红线,非成本限制)
- 子 Agent 返回摘要,不要在主上下文中保留完整代码
- 超过 5 个文件的 feature 使用 explore 子 Agent 进行隔离
- 阶段边界可考虑压缩(丢弃上一阶段临时探索结果)
