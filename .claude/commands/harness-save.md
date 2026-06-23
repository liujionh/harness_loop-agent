---
description: 保存当前会话状态 —— 写入会话文件,更新进度日志
---

# 保存会话状态

持久化当前工作会话状态,以便后续通过 `/harness-resume` 恢复。

## 参数

- `$ARGUMENTS`:可选的 `--note "自定义备注"`,追加到会话记录

## 执行步骤

1. **收集当前状态**:
   - 读取 `.harness/feature_list.json` 获取所有功能的当前状态
   - 检查当前 git 状态(未提交的变更)
   - 回顾本次会话所做的工作

2. **生成会话文件**:
   - 创建目录 `.harness/sessions/`(若不存在)
   - 文件名格式:`YYYY-MM-DD-{short-id}-session.md`
   - 按以下结构写入:

   ```markdown
   # 会话记录 — {日期}

   ## 工作内容(What WORKED)
   - {本次会话成功完成的事项}

   ## 问题记录(What Did NOT Work)
   - {遇到的问题和失败的尝试}

   ## 文件变更(Current State of Files)
   - 修改:{文件列表}
   - 新增:{文件列表}
   - 删除:{文件列表}

   ## 已做决策
   - {关键技术决策及其理由}

   ## 阻塞项
   - {当前阻塞问题,或"无"}

   ## 明确的后续步骤
   - {具体的下一步操作,包含功能 ID 和预期动作}

   ## 备注
   - {通过 --note 提供的自定义备注,或"无"}
   ```

3. **追加变更日志**:
   - 向 `.harness/changes/change-log.jsonl` 追加一条 JSON 记录(字段定义见 `.harness/wiki/data-model.md`):
   ```json
   {"ts":"ISO 8601","change":"save-session","feature":"F001","stage":"save","action":"save","files":[],"tests":"","coverage":"","review":"","commit":""}
   ```

4. **更新 progress.txt**:
   - 追加一条进度记录行:
   ```
   [{日期}] 会话已保存 | 功能:{passed}/{total} | 备注:{note}
   ```

5. **输出保存确认**。

## 输出格式

```
## 会话已保存 ✓

- 会话文件:.harness/sessions/{文件名}
- 变更日志:已追加到 change-log.jsonl
- 进度记录:已更新 progress.txt

### 会话摘要
- 处理的功能:F00X
- 文件变更:{N} 个文件
- 后续步骤:{具体操作}

运行 `/harness-resume --latest` 在下次会话中恢复。
```
