---
name: harness-session
description: Harness 会话管理技能 — 定义启动序列、状态读写协议与会话结束流程
origin: harness
---

# 会话管理技能

## 适用场景
- 每个 Harness Agent 会话启动时
- 状态需要跨会话持久化时
- 会话结束需要保存上下文时

## 启动序列(每个会话必须执行)

```
1. pwd — 确认工作目录
2. git log --oneline -10 — 了解近期改动
3. 读取 .harness/progress.txt — 了解上次进度
4. 读取 .harness/feature_list.json — 了解任务状态
5. 读取 .harness/config/harness.json — 了解配置
6. **记忆注入**:读取 .harness/failure-log.jsonl 的最近 5 条记录(文件不存在则跳过),提取与当前任务相关的失败教训
7. **状态一致性校验**:将上一次 progress.txt 记录中的 commit SHA 与 git log -1 --format=%H 对比
   - 一致:正常继续
   - 不一致:上次会话未正常结束,提示用户确认还原点
8. 检查 .harness/.dirty-marker.json — 若存在,说明上次会话未保存
   - 提示用户:上次会话有未保存改动,建议运行 /harness-resume --latest
9. 清空 .harness/.session-changes.txt — 开启新的文件变更追踪
```

## 状态读写协议

### feature_list.json
- **创建者**:harness-initializer
- **修改规则**:
  - harness-coder:只能修改 `passes`(布尔)和 `notes`(字符串)
  - harness-autopilot:可修改 `notes`(追加评审结论,如 `review: APPROVED v1`)
  - harness-reviewer:不可修改(只读)
  - harness-verifier:不可修改(只读)
  - harness-owner:不可修改(只读)
- **禁止操作**:删除功能、新增功能、修改 id/feature/test_steps/depends_on/priority

### progress.txt
- **格式**:只追加,每个会话一个段落
- **模板**:
  ```
  === Session {date} #{number} ({Agent 角色}) ===
  Target: {目标功能或任务}
  - What worked: {哪些有效}
  - What didn't: {哪些无效}
  - Files changed: {文件清单}
  - Next: {下一步建议}
  ```
- **大小控制**:将陈旧内容归档到会话文件,以保持信息新鲜

### change-log.jsonl
- **格式**:每行一条 JSON 记录,只追加
- **标准字段**(基于 `.harness/wiki/data-model.md`):
  ```json
  {
    "ts": "ISO 8601 时间戳",
    "change": "变更名称(如 feat-user-auth)",
    "feature": "功能 ID(如 F001)",
    "stage": "当前阶段(analyze/code/review/verify/deliver)",
    "action": "动作(implement/fix/review/save)",
    "files": ["变更文件清单"],
    "tests": "测试结果(如 5/5)",
    "coverage": "覆盖率(如 92%)",
    "review": "评审结论(APPROVED/NEEDS_CHANGES)",
    "commit": "Git commit 哈希"
  }
  ```
- **必填字段**:ts, change, feature, stage, action
- **可选字段**:files, tests, coverage, review, commit

## Git 提交格式

```
<type>(<scope>): <description>

Harness-Feature-ID: F{ID}
```

- type: feat / fix / refactor / test / docs / chore
- 必须包含 `Harness-Feature-ID` trailer
- 对重要决策可添加 Constraint/Rejected/Directive trailer

## 会话结束流程

```
1. 更新 progress.txt(追加本次会话记录)
2. 若有代码改动 → git commit(带 trailer)
3. 将会话文件写入 .harness/sessions/
4. 追加 change-log.jsonl(若有改动)
   - 使用脚本:`echo '<json-line>' | python .claude/hooks/append-changelog.py --stdin`
5. 更新 summary.md(如有需要)
6. 清理临时文件:
   - 删除 .harness/.dirty-marker.json
   - 删除 .harness/.session-changes.txt
```

## 钩子集成

项目已配置以下自动钩子(见 `.claude/settings.json`):

| 钩子事件 | 触发条件 | 脚本 | 功能 |
|---------|---------|------|------|
| Stop | 会话结束时 | `.claude/hooks/on-stop.py` | 检测未保存改动,写入脏标记,提示保存 |
| PostToolUse | Write/Edit 之后 | `.claude/hooks/on-file-change.py` | 自动追踪本会话修改的文件 |
| PreToolUse | Write/Edit 之前 | `.claude/hooks/validate-feature-write.py` | 守护 feature_list.json 写入合规性 |

**文件变更追踪**:
- 本会话修改的文件会自动记录到 `.harness/.session-changes.txt`(路径带 `.harness/` 前缀)
- 格式:`ISO8601 时间戳|文件路径`,每个文件只记录一次
- `/harness-save` 读取此文件以生成会话摘要
- `.harness/` 内部文件变更不追踪(避免循环)

**脏标记机制**:
- 当会话异常结束时,`on-stop.py` 会创建 `.harness/.dirty-marker.json`
- 下次会话启动序列检测到此文件,提示用户还原

## 会话文件格式

```markdown
# Session Record — {date} {Agent 角色}

## Goal
{本次会话的目标功能或任务}

## Successes
- {具体列举}

## Failures
- {具体列举}

## Current File Status
| File | Status | Description |
|------|--------|-------------|
| src/a.ts | Added | ... |
| tests/a.test.ts | Modified | ... |

## Decisions Recorded
- {记录重要决策及理由}

## Blockers
- {列举未解决的问题}

## Next Steps
- {明确的下一步动作}
```
