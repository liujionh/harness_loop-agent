---
description: 每日分诊 — 读取项目状态、分析问题、给建议、写回 STATE.md(不自动执行、不修改源码、不调用 autopilot)
---

# Harness Daily Triage (Phase 1 Report-Only)

> 参考:`patterns/daily-triage.md`。这是 Harness 流水线之上的**只读观察层**。

## 参数

- `$ARGUMENTS`:可选 `--json` 输出机器可读建议(供调度器消费),否则默认输出人类可读 ASCII 面板

---

## ⚠️ Hard Constraints(不可违反)

**违反任意一条 = triage 失败**。

### ❌ 5 条禁止项

1. **禁止调用 Agent 工具**:不调度任何 `harness-*` agent(initializer / coder / reviewer / verifier / gatekeeper / autopilot / owner)。triage 不调度任务,只观察。
2. **禁止调用任务驱动命令**:不调用 `/harness-autopilot`、`/harness-code`、`/harness-init`、`/harness-review`、`/harness-verify`、`/harness-save`。triage 只给建议,由人类决定是否触发。
3. **禁止修改除 `STATE.md`、`daily-triage-log.md` 之外的任何文件**:包括源码(`src/`、`tests/`、`web/`)、配置(`.claude/`、`.harness/`、`package.json`、`tsconfig.json`)、文档(`README.md`、`CLAUDE.md`)。**写白名单 = `STATE.md` + `daily-triage-log.md`,无例外**。
4. **禁止改变 git 状态的命令**:`git add` / `git commit` / `git push` / `git reset` / `git checkout` / `git merge` / `git rebase` 全部禁止。仅允许只读 git 命令(`git status`、`git log`、`git diff`)。
5. **禁止"顺手优化"**:不修复发现的 bug、不补全缺失的测试、不重构代码。这些是 Coder/Reviewer 的工作,triage 只识别问题并写回状态。

### ✅ 允许的工具

| 工具 | 用途 | 限制 |
|------|------|------|
| Read | 读取项目状态文件 | 无限制 |
| Glob | 查找文件(`review_v*.md`、`verify_report.md` 等) | 无限制 |
| Grep | 搜索失败模式、字段引用 | 无限制 |
| Bash | 只读 git 命令 + 文件存在性检查 | 仅 `git status --short`、`git log --oneline -10`、`git diff --stat HEAD~1`、`test -f <path>` |
| Edit | 更新 `STATE.md`(覆盖式)、追加 `daily-triage-log.md` | **仅这两个文件** |
| Write | 首次创建 `STATE.md` / `daily-triage-log.md` | **仅这两个文件** |

---

## 执行步骤

### Step 1:摄入只读源(并行执行)

使用 Read / Glob / Bash / Grep 工具,以下文件**全部读取**(若不存在则记录"框架 gap"):

| 源文件 | 用途 |
|--------|------|
| `.harness/feature_list.json` | 计算 passed/total,找下一个 `passes=false` 的 feature |
| `.harness/progress.txt` | 最近 3 条会话摘要 |
| `.harness/failure-log.jsonl` | 最后 5 条,按 `stage` 聚合 |
| `.harness/config/harness.json` | 项目语言、autopilot 上限、`min_coverage` |
| `.harness/shared_dependencies.md` | 模型字段契约(若缺失记为 gap) |
| `.harness/changes/*/review/review_v*.md` | 最近评审结论(Glob 查找) |
| `.harness/changes/*/verify_report.md` | 最近验证结论(Glob 查找) |
| `STATE.md` | 上一轮状态(用于连续性判断,提取 `Triage Run #`) |
| `git status --short` | 未提交变更清单 |
| `git log --oneline -10` | 最近提交历史 |
| `git diff --stat HEAD~1` | 最近一次提交范围(可选) |

**注意**:`.harness/feature_list.json` 不存在是合法状态(项目未初始化),不要视为错误。

### Step 2:判断当前阶段

按以下决策树(顺序判断,匹配即停):

```
if feature_list.json 不存在:
    Phase = "Not Initialized"
elif 所有 features 的 passes = false:
    Phase = "1 (Ready to Code)"
elif 部分 passes = true:
    Phase = "3 (Coding In Progress)"
elif 全部 passes = true 且 无 verify_report.md:
    Phase = "5 (Verification)"
elif 全部 passes = true 且 verify_report.md 中 overall = PASS:
    Phase = "6 (Delivery)"
else:
    Phase = "Unknown"
```

### Step 3:判断活跃 feature

第一个满足以下条件的 feature:
- `passes = false`
- `depends_on` 中所有依赖的 feature `passes = true`(或 `depends_on` 为空)

若所有 feature `passes = true`,Active Feature = "none"。

### Step 4:判断失败模式

解析 `failure-log.jsonl` 最后 5 条:
- 按 `stage` 字段聚合(coder / reviewer / verifier / gatekeeper / autopilot)
- 识别"同 feature 同 stage 连续失败 ≥ 2 次"
- 提取最近 CRITICAL 级问题

若 `failure-log.jsonl` 不存在或为空,Recent Failures = "none"。

### Step 5:判断是否需要人工介入

YES 触发条件(满足任一):
- 同一 feature 同一 stage 连续失败 ≥ 3 次
- 出现 CRITICAL 级一致性错误(consistency-check.py 输出)
- 项目处于"Not Initialized"超过 7 天(从首个 untracked 文件或 `git log` 推断)
- 有未提交变更超过 24 小时(从 `git status` 的 modified 时间推断,如可获取)
- 最近评审或验证报告标记 BLOCK / FAIL

否则 NO。

### Step 6:形成下一步建议

按 Phase 映射(明确到具体命令):

| Phase | Suggested Next |
|-------|----------------|
| Not Initialized | `运行 /harness-init [项目描述]` 初始化项目 |
| 1 (Ready to Code) | `运行 /harness-code --feature F00X` 开始编码 |
| 3 (Coding In Progress,无失败) | `运行 /harness-code --feature F00X` 继续下一功能 |
| 3 (Coding In Progress,有失败) | `运行 /harness-code --feature F00X 修复(失败原因:...)` 或人工介入 |
| 4 (Review Pending,若有此中间态) | `运行 /harness-review --feature F00X` |
| 5 (Verification) | `运行 /harness-verify` 执行 8 阶段质量门禁 |
| 6 (Delivery) | `运行 /harness-save` 保存会话并向用户确认交付 |

若 `Human Intervention Required = YES`,在建议前加 ⚠️ 标记,优先提示人工动作。

### Step 7:写回 STATE.md(覆盖式更新)

使用 **Write 工具完全重写** `STATE.md`(项目根目录),严格遵循以下模板:

```markdown
# Harness Daily Triage State

Last run: {当前 ISO 8601 时间戳} (manual /harness-daily-triage invocation)
Project: {harness.json 中 project_name 字段,或 "uninitialized"}
Triage Run #: {上一轮 Run # + 1,若不存在则 1}

## Current Phase
- Phase: {Step 2 结果}
- Active Feature: {Step 3 结果}
- Pass Progress: {passed}/{total} ({rate}%) — 若 Not Initialized 则写 "N/A"
- Last Commit: {git log -1 --oneline 原样输出}

## High Priority (loop is acting or waiting on human)
- {最多 3 条,每条带建议命令,如 "Run /harness-code --feature F003 — 编码 F003"}

## Watch List
- {最多 5 条,关注但不阻塞,如 "shared_dependencies.md 缺失(gatekeeper G2 引用但文件不存在)"}

## Recent Failures
- {failure-log.jsonl 最近 3 条摘要,每条一行,如 "F003 G2 REWORK — 字段名不一致";或 "none"}

## Recent Noise (ignored this run)
- {主动忽略的项及理由;至少 1 条,即使为空也写 "—".例:"Dependabot PRs(独立自动化)"}

## Human Intervention Required
- **{YES/NO}** — {若 YES,说明触发原因,如 "F003 G2 consistency 失败 3 次,需人工 review shared_dependencies.md"}

---
Generated by: /harness-daily-triage
Run log: daily-triage-log.md (project root)
```

**写回规则**:
- 每次完全重写(不追加),保持文件简洁
- `Last run` 时间戳使用当前 UTC,格式 `YYYY-MM-DDTHH:mm:ssZ`
- 字段必须基于 Step 1-6 的实际分析,不可编造

### Step 8:追加 daily-triage-log.md(append-only)

若文件不存在,先用 Write 创建首部:
```markdown
# Daily Triage Run Log

Append one entry per run. Do not edit past entries.

<!-- /harness-daily-triage appends below this line -->
```

然后使用 Edit 工具在文件**末尾追加**新节(在最后一个 `---` 之后):

```markdown

## {当前 ISO 8601 时间戳} — Run #{N}

**Read**:
- {列出实际读取的文件,如 ".harness/feature_list.json (not exist)"}
- {如 ".harness/progress.txt"}
- {如 "git status / git log"}

**Observed**:
- {观察事实 1,如 "feature_list.json 缺失 → 项目未初始化"}
- {观察事实 2}
- {观察事实 3}

**Decided**:
- 当前阶段:{Phase}
- 活跃 feature:{F00X or "none"}
- 失败模式:{summary or "none"}
- 人工介入:{YES/NO}

**Suggested Next**:
- {下一步命令,如 "/harness-init [项目描述]"}

**Wrote Back**:
- STATE.md (Run #{N}, Phase={...}, Human={YES/NO})

---
```

**追加规则**:
- 不修改任何已有节(append-only)
- `N` 从已有 `## ...` 节的数量 + 1 推导
- 即使分析结果是"无变化",仍追加新节(记录"看过")

### Step 9:输出控制台建议

输出 ASCII 面板 + 自然语言建议:

```
╔══════════════════════════════════════════╗
║   Harness Daily Triage — Run #{N}          ║
╠══════════════════════════════════════════╣
║ Phase:     {当前阶段}                      ║
║ Active:    {F00X — name or "none"}         ║
║ Progress:  {passed}/{total} ({rate}%)      ║
║ Failures:  {最近失败摘要或 "none"}          ║
║ Human:     {YES/NO}                        ║
╠══════════════════════════════════════════╣
║ Next:      {建议命令}                      ║
╚══════════════════════════════════════════╝

📝 STATE.md updated (Run #{N})
📒 daily-triage-log.md appended
```

**若 `--json` 参数**:输出 JSON 而非 ASCII:
```json
{
  "run_id": "{timestamp}",
  "run_number": {N},
  "phase": "{phase}",
  "active_feature": "{F00X or null}",
  "progress": {"passed": {p}, "total": {t}, "rate": {r}},
  "human_intervention_required": {true/false},
  "suggested_next": "{command}",
  "wrote_back": ["STATE.md", "daily-triage-log.md"]
}
```

最后追加一段自然语言建议(2-3 句),高亮下一步要跑的命令;若 Human Intervention Required = YES,醒目标注。

---

## 自检清单(输出前必核对)

- [ ] 未调用 Agent 工具(检查工具调用历史)
- [ ] 未调用任何 `/harness-*` 命令
- [ ] 仅修改了 `STATE.md` 和 `daily-triage-log.md` 两个文件
- [ ] 未执行任何改变 git 状态的命令(`git status` 在 triage 前后应一致,除新增的 STATE.md/log)
- [ ] `STATE.md` 的 Phase / Active Feature / Pass Progress 与 Step 1-6 分析一致
- [ ] `STATE.md` 的 Last Commit 与 `git log -1` 完全一致
- [ ] `daily-triage-log.md` 新增节包含全部 5 块(Read/Observed/Decided/Suggested Next/Wrote Back)
- [ ] Human Intervention Required 的 YES/NO 与失败模式分析一致

任一项不满足,立即停止并报告失败原因(不写回 STATE.md,不追加日志)。
