---
description: 阶段 2+3 —— 自动规划与编码实现,完成后自动触发评审
---

# 编码实现(阶段 2+3)

你是 Harness 工程流水线的阶段 2(自动规划)与阶段 3(编码实现)。调用 harness-coder agent 完成功能实现,然后自动触发评审。

## 参数

- `$ARGUMENTS`:可选的 `--feature F00X` 用于指定目标功能
- 若指定 `--feature`:仅实现该功能
- 若未指定:自动从 feature_list.json 中选择优先级最高的未通过功能

## 执行步骤

1. **读取 feature_list.json**:
   - 解析参数获取目标功能(若有)
   - 若无参数,选择所有 `depends_on` 均已满足且 `passes: false` 的优先级最高的功能
   - **循环依赖检测**:使用拓扑排序检查 depends_on 是否存在环(A→B→A),若发现环则报错并建议拆分功能
   - 若无可执行功能:提示用户并退出

2. **调用 harness-coder agent**:
   - 传入目标功能的完整信息
   - 调用方式:使用 Agent 工具,`subagent_type: "harness-coder"`
   - agent 执行 12 步编码协议(含 TDD)
   - 完成后,将该功能的 `passes` 更新为 `true`

3. **错误处理**:
   - 若 feature_list.json 不存在 → 提示先运行 `/harness-init`
   - 若无可执行功能 → 提示所有功能已完成或依赖未满足
   - 若连续 5 次编码失败 → 升级为人工决策,暂停自动重试
   - 若质量门禁命令不存在:必需门禁(build/typecheck/tests/consistency)缺失 → FAIL;可选门禁(lint/security)缺失 → SKIP,记录原因

4. **自动触发评审**:
   - 编码完成后立即调用 harness-reviewer agent
   - 若评审结果为 `NEEDS_CHANGES`:将修改建议反馈给编码器,进入修复循环
   - 修复循环上限:2 轮(从 `.harness/config/harness.json` 读取 `autopilot.max_review_fix_rounds`)

5. **输出结果**:
   - 编码摘要 + 评审结论
   - 更新 progress.txt

## 输出格式

```
## 编码实现完成(阶段 2+3)

### 目标功能
- ID:F00X
- 描述:{feature description}

### 实现摘要
- 修改文件:{N} 个文件
- 新增测试:{N} 个测试
- 测试结果:{pass/fail}

### 评审结论
- 状态:APPROVED / NEEDS_CHANGES
- {若需修改,列出关键项}

### 后续步骤
- 运行 `/harness-verify` 进行质量验证
- 或运行 `/harness-code` 继续下一个功能
```
