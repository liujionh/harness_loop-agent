---
description: 阶段 4 —— 代码评审,产出 APPROVED 或 NEEDS_CHANGES 结论
---

# 代码评审(阶段 4)

你是 Harness 工程流水线的阶段 4。对已完成的功能进行结构化代码评审,产出明确的通过/需修改结论。

## 参数

- `$ARGUMENTS`:可选的 `--feature F00X` 用于指定评审目标
- 若指定 `--feature`:评审该功能的代码变更
- 若未指定:在 feature_list.json 中查找最近的 `passes: true` 功能

## 执行步骤

1. **确定评审目标**:
   - 解析 `--feature` 参数(若有)
   - 若无参数:在 feature_list.json 中查找最后一个 `passes: true` 的功能
   - 若无可评审功能:提示用户并退出

2. **读取变更上下文**:
   - 使用 Glob 在 `.harness/changes/*/analysis/spec.md` 中查找包含该功能的变更目录
   - 从 spec.md 读取该功能的验收标准
   - 读取 test_steps 作为评审检查点
   - 读取该功能的 git commit diff(通过 `Harness-Feature-ID` trailer 定位)

3. **调用 harness-reviewer agent**:
   - 调用方式:使用 Agent 工具,`subagent_type: "harness-reviewer"`
   - 传入功能信息和相关上下文
   - agent 执行三阶段评审(合规性 → 测试有效性 → 代码质量)
   - 输出严重级别评级和修改建议

4. **错误处理**:
   - 若无可评审功能 → 提示先运行 `/harness-code`
   - 若变更目录不存在 → 提示需求分析可能未完成
   - 若评审循环达到 2 轮上限 → 升级为人工决策

5. **输出评审报告**:
   - 展示评审结论和详细发现
   - 若为 `NEEDS_CHANGES`:列出具体修改项,并建议运行 `/harness-code` 进行修复

## 输出格式

```
## 代码评审报告(阶段 4)

### 评审目标
- 功能:F00X — {描述}
- 变更文件:{N} 个文件

### 评审结论:APPROVED / NEEDS_CHANGES

### 发现
| 严重级别 | 文件 | 描述 |
|----------|------|-------------|
| CRITICAL/HIGH/MEDIUM/LOW | {file:line} | {问题描述} |

### 建议操作
- APPROVED → 运行 `/harness-verify` 进入验证阶段
- NEEDS_CHANGES → 运行 `/harness-code --feature F00X` 进行修复
```
