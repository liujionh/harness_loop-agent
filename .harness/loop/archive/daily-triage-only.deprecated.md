DEPRECATED: 本文件不再作为执行协议。唯一 Loop 协议源为 `.harness/loop.md`。

- 归档时间:2026-06-30T00:00:00Z(批处理时间,实际归档动作见 git log)
- 归档原因:
  1. 与 `.harness/loop.md` 顶部"唯一协议源"声明直接冲突——本文件 line 3 也自称"唯一 loop 协议源"
  2. CronCreate 注册名不一致:本文件用 `harness-daily-triage-loop`,loop.md 用 `harness-loop-daily-triage`
  3. daily-triage 执行步骤被本文件与 loop.md 双重定义,容易让执行者选错源
- 后续维护:禁止恢复为本执行协议;若需 daily-triage 协议变更,直接改 `.harness/loop.md`。
- 当前协议位置:`.harness/loop.md` §4 Pattern 1 daily-triage Runtime Protocol(L1 report-only,7 个 Step)

---

# 以下为归档时点的原始内容(仅作历史留存,不再生效)

---

# Daily Triage Loop 约束

本文件是 Harness 的唯一 loop 协议源。Claude Code / Harness 只要被要求启动
`daily-triage`，必须先读取本文件，并按本文件执行。

目标：每 10 分钟自动巡检一次项目状态，发现低风险小问题就处理，发现高风险问题就升级，并把证据写入 `.harness/loop/loop-runs.jsonl`。

---

## 1. Pattern

```yaml
id: daily-triage
cadence: "*/10 * * * *"
executor: harness-coder
run_log: .harness/loop/loop-runs.jsonl
```

只实现 `daily-triage`。其他 Loop Engineering pattern 不在本 Phase 0 范围。

---

## 2. 首次触发

首次手动触发 `daily-triage` 时，先注册自运行定时任务，再执行本轮 manual triage。

### 2.1 注册 CronCreate

先用 `CronList` 检查是否已有 `harness-daily-triage-loop`。

如果没有，调用 `CronCreate`：

```yaml
name: harness-daily-triage-loop
schedule: "*/10 * * * *"
recurring: true
durable: false
prompt: |
  读取 .harness/loop.md。
  按 daily-triage 协议执行一次 scheduled 触发。
  trigger_source 必须是 scheduled。
  将结果追加到 .harness/loop/loop-runs.jsonl。
  将人类可读摘要追加到 .harness/progress.txt。
```

注册成功后输出：

```text
[LOOP-INIT] CronCreate task 'harness-daily-triage-loop' registered, will run every 10 minutes
```

如果当前环境没有 `CronCreate`，必须明确报告：

```text
[LOOP-CANNOT-AUTORUN] CronCreate unavailable
```

不要用本地脚本、PowerShell、Python loop 冒充 CronCreate。

---

## 3. 每次运行

每次 manual 或 scheduled 触发都按下面顺序执行。

### Step 1 - Stop / Skip

1. 如果 `.harness/loop/PAUSE` 存在，输出并停止，不写日志：
   ```text
   [LOOP-PAUSED] stop switch active, skip daily-triage
   ```
2. 如果触发源是 `scheduled`，且最近一次 `daily-triage` 距当前时间小于 10 分钟，输出并停止，不写日志：
   ```text
   [LOOP-SKIP] daily-triage last run <10m
   ```
3. 手动触发允许绕过 10 分钟节流，但日志必须写 `"trigger_source":"manual"`。

### Step 2 - Scan

只读取这些输入：

- `.harness/feature_list.json`
- `.harness/progress.txt`
- `.harness/failure-log.jsonl`
- `git log --oneline -10`
- `.harness/loop/loop-runs.jsonl`

缺失文件按空输入处理。不要创建新的 `feature_list.json`。

### Step 3 - Decide

把候选项分成四类：

- `no-op`：没有可处理事项
- `fix-proposed`：typo、文档、极小单文件文本修正
- `escalated`：auth、security、schema、infra、跨模块、设计不明确
- `report-only`：只报告观察，不自动行动

### Step 4 - Act Or Escalate

只允许自动处理低风险小修：

- typo
- 文档修正
- 极小单文件文本修正

永远不要自动修改：

- `.harness/loop.md`
- `CLAUDE.md`
- `.claude/rules/*.md`
- `.claude/hooks/*.py`
- `.claude/scripts/harness-audit.py`
- `.claude/scripts/harness-self-test.py`
- auth / security / password / token / session
- schema / migration
- CI / Docker / deploy / workflow

触发高风险时，写入 `.harness/progress.txt`：

```text
[LOOP-ESCALATED <ISO 8601>] <ref>: <summary> -> <suggested action>
```

### Step 5 - Log

每次真正运行完成后，向 `.harness/loop/loop-runs.jsonl` 追加一行 JSON：

```json
{"run_id":"<ISO 8601>","pattern":"daily-triage","duration_s":0,"items_found":0,"actions_taken":0,"escalations":0,"tokens_estimate":0,"readiness_score":100,"outcome":"no-op","trigger_source":"manual"}
```

字段要求：

- `pattern` 必须是 `daily-triage`
- `outcome` 只能是 `no-op`、`report-only`、`fix-proposed`、`escalated`、`budget-exceeded`
- `trigger_source` 只能是 `manual`、`scheduled`、`autopilot`

同时向 `.harness/progress.txt` 追加：

```text
[LOOP-RUN <ISO 8601>] pattern=daily-triage outcome=<outcome> acted=<K> escalated=<L>
```

### Step 6 - Report

返回摘要：

```text
[loop-daily-triage] run_id=<ISO 8601> trigger=<manual|scheduled|autopilot>
  scanned:    <N> signals
  decided:    items=<M> readiness=<score>
  acted:      <K> low-risk fixes
  escalated:  <L> human-gated items
  outcome:    <no-op|report-only|fix-proposed|escalated|budget-exceeded>
```

---

## 4. 验证

运行：

```bash
python .claude/scripts/loop-runs-validate.py .harness/loop/loop-runs.jsonl
```

通过标准：

- 首次 manual 触发后，`loop-runs.jsonl` 出现 `"trigger_source":"manual"`
- 10 分钟后自动触发，`loop-runs.jsonl` 出现 `"trigger_source":"scheduled"`
- validator 输出 `PASS`
- `progress.txt` 有对应 `[LOOP-RUN ...]`

成功时可以说：

```text
PASS: Harness 通过读取 .harness/loop.md，已实现 daily-triage 每 10 分钟自运行。
```
