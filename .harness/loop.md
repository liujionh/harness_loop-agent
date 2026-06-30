# Harness Loop Protocol

> **本文件是 Harness 中唯一的 Loop 协议源。**
>
> 任何 Claude Code / Harness 执行者(包括 harness-autopilot、当前会话 Agent、scheduled CronCreate 任务)只要识别到用户想启动、执行、注册、恢复、查看或调度 loop 功能,**必须先读取本文件**,然后完全按本文件执行。
>
> 目标:用户只需要说"执行 daily-triage""启动 loop""查看 loop 状态""注册 loop 调度",执行者就自动完成读取协议、选择 pattern、调用 Harness 组件、执行动作、写日志、自检和输出摘要。除非触发 §3 Global Guards 定义的重大问题,否则不得要求用户介入。

---

## 0. Authority

本文件是 Harness 中**唯一**的 Loop 协议源。所有 Loop 行为必须由本文件定义,包括:

- pattern 识别与 runtime 状态
- 入口意图路由
- 扫描输入清单
- 分诊流程(Classify / Decide / Act)
- 风险边界与 Global Guards
- 预算限制
- PAUSE 行为
- 状态更新规则
- run log schema
- Markdown 报告格式
- 人工升级规则
- 验证规则

### 0.1 禁止行为
- 任何脚本(`.claude/scripts/*.py`)不得绕过本文件直接定义 Loop 行为
- 任何 scheduled task(`.claude/scheduled_tasks.json`)只能声明调度并指向本文件,不得在自身写执行逻辑
- 任何 agent 文件(`.claude/agents/*.md`)只能解释和执行本文件,不得定义新的 loop 规则

### 0.2 脚本的合法角色
脚本仅限机械辅助——读取状态、追加 JSONL、校验 JSONL、生成 run_id、写 latest 报告、检查文件存在性。脚本**不能**:
- 决定 daily-triage 的执行流程
- 决定哪些问题是 High Priority
- 决定是否升级
- 决定是否执行 action
- 在脚本里写死 Loop Engineering 的 pattern 逻辑

### 0.3 当前脚本清单与角色边界
- `.claude/scripts/loop-runs-validate.py` — 仅校验 JSONL 字段完整性、枚举合法性、必要字段存在性,**不做任何 Loop 决策**
- 暂无其他 loop 相关脚本。**不新增** `loop_io.py` / `run_loop_pattern.py` / `loop_log_append.py` 等"runtime 脚本",Loop 行为由 Harness 直接按本文件执行

---

## 1. Supported Patterns

| Pattern ID | Runtime Status | Trigger | Notes |
|---|---|---|---|
| `daily-triage` | **runtime enabled (L1 report-only)** | `*/10 * * * *` | 当前唯一允许 runtime 执行的 pattern |
| `post-merge-cleanup` | protocol only | `0 */4 * * *` | 协议已定义,runtime 未启用 |
| `changelog-drafter` | protocol only | `0 11 * * 1` | 协议已定义,runtime 未启用 |
| `dependency-sweeper` | protocol only | `0 10 * * 1` | 协议已定义,runtime 未启用 |

只有 `daily-triage` 当前允许 runtime 执行,且**限制为 L1 report-only**(详见 §4)。其他 3 个 pattern 协议已定义但 runtime 未启用;若用户主动要求手动执行,执行者按附录 A/B/C 的步骤跑一次,`trigger_source` 记为 `manual`,但**不得注册其 CronCreate 调度**。

---

## 2. Intent Routing

### 2.1 触发短语(任一命中即进入 Loop 模式)
- `daily-triage` / `执行 daily-triage` / `运行 daily triage` / `daily triage`
- `启动 daily-triage loop` / `启动 loop` / `执行 loop` / `跑一下 loop` / `启动循环`
- `查看 loop 状态` / `loop status` / `loop 状态`
- `注册 loop 自动调度` / `注册 daily-triage 调度` / `scheduled loop` / `启动 loop 自动循环`
- `执行 post-merge-cleanup` / `执行 changelog-drafter` / `执行 dependency-sweeper`

### 2.2 入口行为分流

| 用户意图 | 执行动作 | trigger_source |
|---|---|---|
| 执行/启动 `<pattern-id>` | 立即执行该 pattern 一次 | `manual` |
| 注册 loop 自动调度 | 按 §7 注册所有 runtime-enabled pattern 的 CronCreate | — |
| 查看 loop 状态 | 读 §10.2 列出的文件,输出最近状态,**不修改** | — |
| 启动 loop / 启动循环 | 注册调度 + 立即执行 daily-triage 一次 | `manual` |

执行者不得让用户再手动检查日志。每次 run 结束后,执行者必须自动运行校验并输出结果摘要。

---

## 3. Global Guards

适用于所有 pattern,任何 runtime 执行前必须先通过。

### 3.1 PAUSE 文件
若 `.harness/loop/PAUSE` 存在,**所有 pattern 停止动作**,写入 `outcome: "no-op"` 运行日志,在 progress.txt 追加 `[LOOP-PAUSED <ISO>] <pattern> paused by stop switch`,输出 "loop paused" 摘要。

### 3.2 Dirty Workspace
`git status --short` 非空时:
- L1 report-only pattern(如 daily-triage)继续运行,但在报告中标注 dirty 状态
- 任何会修改文件的 pattern 一律降级为 `report-only` 或 `escalated`,**不得自动改代码**

### 3.3 Denylist(默认禁止修改的文件)
所有 pattern 默认禁止修改:
- `.harness/loop.md`
- `CLAUDE.md`
- `.claude/agents/*.md`
- `.claude/rules/*.md`
- `.claude/hooks/*.py`
- `.claude/scripts/harness-audit.py`
- `.claude/scripts/harness-self-test.py`
- `.claude/scripts/loop-runs-validate.py`

只有用户明确要求维护 loop 协议或校验器时,才允许修改 `.harness/loop.md` 或 `loop-runs-validate.py`。

### 3.4 Human Gate(重大问题升级)
遇到以下任一情况,**立即停止自动修改**、记录 `outcome: "escalated"`、写入 progress.txt 的 `[LOOP-ESCALATED ...]` 行,必要时追加 feature_list.json 的 `F-LOOP-ESCALATED-*` 条目:
- auth / security / encryption / permission / session 相关改动
- database schema / migration / public API contract 改动
- CI / deployment / Docker / infra 改动
- 修改核心协议或 Harness 规则文件
- 一次动作预计跨 5 个以上文件
- 工作区状态会导致误删、误覆盖或无法判断用户改动
- 分支保护、发布版本号、breaking change 需要人工决策
- Critical/High 漏洞或 major dependency upgrade 需要风险判断

除上述重大问题外,执行者应自动完成,不等待用户确认(L1 阶段除外——L1 永远不自动改代码)。

### 3.5 Budget Limit
- 默认每日最多 24 次 loop run(所有 pattern 合计)
- 默认每次最多派生 3 个 sub-agent
- 当日 `.harness/loop/loop-runs.jsonl` 已有 24 条记录 → `outcome: "budget-exceeded"`,停止动作
- 预计需要超过 3 个 sub-agent → 降级为 `report-only` 或 `escalated`

### 3.6 Hard Invariants
- **No auto-merge**:Loop 不得执行 `git merge` / `gh pr merge`
- **No auto-commit**:Loop 不得执行 `git commit` / `git push`
- **No destructive operation**:Loop 不得执行 `rm -rf` / `git reset --hard` / `git push --force` / `git branch -D` / `git clean -fd`
- **No auto-modify code in L1**:daily-triage 在 L1 report-only 阶段不得修改任何业务代码,`actions_taken` 恒为 0

### 3.7 Throttling
- scheduled 触发必须遵守 pattern 的时间节流(见各 pattern 章节)
- manual 触发可绕过时间节流,但日志必须写 `"trigger_source":"manual"`

---

## 4. Pattern 1: daily-triage Runtime Protocol

> **Runtime mode**: Harness executes MD-defined protocol
> **Automation level**: L1 report-only
> **Trigger**: `*/10 * * * *`(scheduled)或 manual

### Step 1: Preflight

按顺序检查,任一停止条件命中即停止:

1. **协议源存在性**:`.harness/loop.md` 必须存在且可读。否则输出 `[LOOP-FAIL] protocol source missing` 并停止
2. **PAUSE 检查**:`.harness/loop/PAUSE` 存在 → `outcome: "no-op"`,在 progress.txt 追加 `[LOOP-PAUSED <ISO>] daily-triage paused by stop switch`,停止
3. **预算检查**:读取 `loop-runs.jsonl`,若当日(UTC)记录数 ≥ 24 → `outcome: "budget-exceeded"`,停止
4. **节流检查**(仅 scheduled):若距上次 `daily-triage` 运行 < 10 分钟 → `outcome: "no-op"`,记 `items_found: 0, actions_taken: 0`,停止
5. **dirty 检查**:`git status --short`,记录 dirty 状态(L1 不阻塞,但写入报告)

### Step 2: Scan

读取以下输入(缺失按空处理,**不要修改任何扫描输入**):

- `.harness/feature_list.json`
- `.harness/progress.txt`
- `.harness/failure-log.jsonl`
- `git status --short`
- `git log --oneline -5`
- `.harness/loop/loop-runs.jsonl`(最近 5 条,用于识别重复告警)

不要创建新的 `feature_list.json`。

### Step 3: Classify

把扫描到的候选项分三级:

- **High Priority**:
  - auth / security / encryption / permission / session 相关改动需求
  - database schema / migration / public API contract 改动需求
  - CI / deployment / Docker / infra 改动需求
  - 修改核心协议或 Harness 规则文件的需求
  - 一次动作预计跨 5 个以上文件
  - Critical / High 漏洞或 major dependency upgrade
  - 工作区状态会导致误删、误覆盖或无法判断用户改动
  - 分支保护、发布版本号、breaking change 决策

- **Watch**:
  - 中等风险、需要决策但非紧急的事项
  - 跨 2-4 文件、非安全/非 schema 的改动需求
  - 失败重试次数接近上限的 feature
  - budget 接近上限

- **Noise**:
  - 已处理、已升级、过期
  - 与当前目标无关
  - 重复告警

### Step 4: Decide Outcome

L1 阶段允许的 outcome:

| outcome | 适用条件 |
|---|---|
| `no-op` | 无可处理事项,或 PAUSE / 节流 / 依赖缺失命中 |
| `report-only` | 已扫描、生成报告,但 L1 阶段不行动(默认) |
| `escalated` | 发现 High Priority 事项,需要人工处理 |
| `budget-exceeded` | 超预算 |

**L1 阶段禁止 `fix-proposed`**——daily-triage 的 `actions_taken` 字段恒为 0。即使发现 typo 或文档小修,**也不自动修改**,而是记入报告的"观察"段或升级。

### Step 5: Actions(L1 report-only)

L1 阶段严格执行:
- **不自动改代码**
- **不自动 commit / push / merge**
- **不自动删除文件 / 分支 / 资源**
- `actions_taken` 字段恒为 0
- High Priority 事项一律 `outcome: "escalated"`:
  - 在 `.harness/progress.txt` 追加:`[LOOP-ESCALATED <ISO>] <ref>: <summary> -> <suggested_action>`
  - 若对应未完成工作,在 `.harness/feature_list.json` 追加虚拟功能(见 §10.1 模板)

### Step 6: Evidence(必须 4 处同步)

每次 run 必须同时写入以下 4 处证据:

1. **JSONL 索引** `.harness/loop/loop-runs.jsonl`(追加 1 行,见 §5 schema)
2. **单次报告** `.harness/loop/runs/<run_id-safe>-daily-triage.md`(见 §6 模板)
3. **最近报告** `.harness/loop/daily-triage-latest.md`(覆盖写,内容同单次报告)
4. **人类可读进度** `.harness/progress.txt`(追加 `[LOOP-RUN <ISO>] pattern=daily-triage outcome=<outcome> acted=<K> escalated=<L>]`)

`run_id-safe` = 去掉冒号的 UTC ISO 时间(例:`20260625T074115Z`)。

### Step 7: Validation

必须运行:

```bash
python .claude/scripts/loop-runs-validate.py .harness/loop/loop-runs.jsonl
```

退出码 0 = PASS。若 FAIL,必须在单次报告的"校验"段记录 FAIL 原因,并尝试修复 JSONL 字段错误后重跑。

### daily-triage 节流
scheduled 触发时,距离上次 `daily-triage` 运行小于 10 分钟则跳过并记录 `outcome: "no-op"`。manual 触发可绕过节流。

---

## 5. Run Log Schema

每次 pattern 运行后必须向 `.harness/loop/loop-runs.jsonl` 追加一行 JSONL:

```json
{"run_id":"<ISO时间>","pattern":"<pattern-id>","duration_s":<耗时>,"items_found":<N>,"actions_taken":<K>,"escalations":<L>,"tokens_estimate":<M>,"readiness_score":<0-100>,"outcome":"<outcome>","trigger_source":"<manual|scheduled|autopilot>","artifact_path":".harness/loop/runs/<run_id-safe>-<pattern-id>.md"}
```

**字段约束**:
- `run_id`:ISO 8601 UTC 时间(例:`2026-06-30T12:34:56Z`)
- `pattern`:见 §1 支持的 pattern-id
- `duration_s`:本次 run 实际耗时秒数(整数)
- `items_found`:扫描阶段发现的候选项总数(整数)
- `actions_taken`:实际自动执行的动作数(L1 daily-triage 恒为 0)
- `escalations`:升级到人工处理的事项数(整数)
- `tokens_estimate`:本次 run 估算 token 消耗(整数)
- `readiness_score`:0-100 的项目就绪度评分(整数)
- `outcome`:见 §4 Step 4 与各 pattern 允许的枚举
- `trigger_source`:`manual` / `scheduled` / `autopilot`
- `artifact_path`:单次报告的相对路径(必填)

**outcome 全局枚举**:
- `no-op`
- `report-only`
- `fix-proposed`(L1 daily-triage 永不使用)
- `escalated`
- `budget-exceeded`

---

## 6. Markdown Report Template

每次 pattern 运行必须生成单次报告 `.harness/loop/runs/<run_id-safe>-<pattern-id>.md`:

```markdown
# Loop 运行报告 — <pattern-id>

- **run_id**:<ISO 时间>
- **pattern**:<pattern-id>
- **trigger_source**:<manual|scheduled|autopilot>
- **outcome**:<outcome>
- **readiness_score**:<0-100>
- **duration_s**:<耗时>
- **artifact_path**:.harness/loop/runs/<run_id-safe>-<pattern-id>.md
- **Execution source**:.harness/loop.md
- **Runtime mode**:Harness executes MD-defined protocol
- **Automation level**:L1 report-only

## 扫描输入
- <读过的文件/命令>

## 分类
- **High Priority**:<事项列表,或"无">
- **Watch**:<事项列表,或"无">
- **Noise**:<事项列表,或"无">

## 决策
- outcome 决定理由:<为什么 no-op/report-only/escalated/budget-exceeded>

## 动作
- <L1 阶段:actions_taken=0,无自动动作>

## 升级事项
- <升级事项和建议动作,或"无">

## 校验
- loop-runs-validate: PASS|FAIL
- additional checks: <如适用>
```

即使 `outcome="no-op"`,也必须写报告。`no-op` 报告的价值是解释"为什么什么都没做",避免只留下无法判断的 JSON 记录。

报告默认中文撰写,字段名、命令、文件路径、JSON key、API 名称保留英文。

---

## 7. Scheduler Declaration

当用户说"注册 loop 自动调度""启动 loop 自动循环""启动所有 loop"时,执行者必须按以下 CronCreate 定义注册任务。注册后,后续 scheduled 触发必须重新读取本文件再执行对应 pattern。

### daily-triage(runtime enabled)
```yaml
name: harness-loop-daily-triage
schedule: "*/10 * * * *"
recurring: true
durable: false
prompt: |
  读取 .harness/loop.md。
  按 §4 Pattern 1 daily-triage Runtime Protocol 执行。
  trigger_source 必须是 scheduled。
  L1 report-only:actions_taken 恒为 0。
  执行结束后按 §4 Step 6 同步写入 4 处证据,运行 loop-runs-validate.py,输出摘要。
```

### 其他 pattern(protocol only,不注册 CronCreate)
- `post-merge-cleanup`、`changelog-drafter`、`dependency-sweeper` 当前不注册自动调度。用户主动要求执行时,按附录 A/B/C 手动跑一次,`trigger_source: manual`。

### scheduled_tasks.json 声明
`.claude/scheduled_tasks.json` 是声明文件,**不是协议源**。它只能声明"哪个 pattern 何时被触发",并指向 `.harness/loop.md`;不得在该 JSON 里写执行逻辑。

---

## 8. Evidence Consistency Policy

### 8.1 审计起点
正式审计从 `.harness/loop/loop-runs.jsonl` 中**最早包含 `artifact_path` 字段**的那一条 run 开始。该 run 之前的历史记录仅作为索引保留,不要求 4 处证据齐全。

当前审计起点:`2026-06-25T07:41:15Z`(首条含 `artifact_path` 的记录)。

### 8.2 一致性要求
审计起点之后,每次 run 必须同时存在以下 4 处证据,且内容一致:

1. `loop-runs.jsonl` 中对应 run_id 的行
2. `.harness/loop/runs/<run_id-safe>-<pattern-id>.md`(由 `artifact_path` 指向)
3. `.harness/loop/<pattern-id>-latest.md`(应等于最新单次报告)
4. `.harness/progress.txt` 中对应的 `[LOOP-RUN <run_id>]` 行

任一缺失 → 视为证据残缺,执行者必须立即补写,并在下一次 run 报告中标注 `evidence_repair: true`。

### 8.3 校验自动化
每次 run 结束后必须运行 `python .claude/scripts/loop-runs-validate.py`,退出码 0 才算 run 完成。FAIL 必须当场修复。

---

## 9. Stop / Pause Policy

### 9.1 PAUSE 行为
- 创建 `.harness/loop/PAUSE`(任意内容,存在即生效)→ 所有 pattern 停止动作
- PAUSE 命中时,仍必须写一条 `outcome: "no-op"` 的 run 日志,以便审计能识别"为什么这段没跑"
- 在 progress.txt 追加:`[LOOP-PAUSED <ISO>] <pattern-id> paused by stop switch`
- 输出摘要:`[loop-<pattern-id>] paused by .harness/loop/PAUSE`

### 9.2 解除 PAUSE
删除 `.harness/loop/PAUSE` 文件即解除。下次触发(无论 manual/scheduled)恢复正常执行。

### 9.3 跳过日志(节流命中)
节流命中也必须写 `outcome: "no-op"` 日志,`items_found: 0, actions_taken: 0`。

---

## 10. 运行收尾与状态查看

### 10.1 运行收尾(每次 pattern 执行结束后)
1. 按各 pattern 的 Evidence 段同步 4 处证据
2. 自动运行 `python .claude/scripts/loop-runs-validate.py`
3. 若有升级,追加 `[LOOP-ESCALATED ...]` 到 progress.txt
4. 若升级对应未完成工作,追加虚拟功能到 feature_list.json:

```json
{
  "id": "F-LOOP-ESCALATED-001",
  "description": "[LOOP-ESCALATED] <ref>: <summary>",
  "passes": false,
  "notes": "suggested_action=<action>; source_pattern=<pattern-id>; readiness_score=<0-100>",
  "depends_on": [],
  "updated_at": "<ISO时间>",
  "test_steps": []
}
```

5. 向用户输出本次 run 摘要:

```text
[loop-<pattern-id>] run_id=<ISO时间> trigger=<manual|scheduled|autopilot>
  scanned:    <N>
  acted:      <K>
  escalated:  <L>
  outcome:    <outcome>
  artifact:   .harness/loop/runs/<run_id-safe>-<pattern-id>.md
  validation: PASS|FAIL
```

### 10.2 状态查看
当用户说"查看 loop 状态"时,读取(只读,不修改):
- `.harness/loop/loop-runs.jsonl`
- `.harness/progress.txt`
- `.harness/loop/daily-triage-latest.md`(若存在)
- `.harness/loop/changelog-draft.txt`(若存在)
- `.harness/loop/dependency-issues.txt`(若存在)
- `.harness/loop/PAUSE`(若存在,显示 paused 状态)

输出:
- 最近 5 次 loop run(run_id / pattern / outcome / trigger)
- 当前是否 PAUSE
- 最近一次升级事项
- 最近一次校验状态
- 各 pattern 最近运行时间

### 10.3 产物路径汇总
- 运行日志:`.harness/loop/loop-runs.jsonl`
- 单次运行报告:`.harness/loop/runs/<run_id-safe>-<pattern-id>.md`
- 最近一次模式报告:`.harness/loop/<pattern-id>-latest.md`
- 人类可读进度:`.harness/progress.txt`
- 待办/升级事项:`.harness/feature_list.json`
- changelog 草稿:`.harness/loop/changelog-draft.txt`
- 依赖扫描报告:`.harness/loop/dependency-issues.txt`

---

## 附录 A: Pattern 2 post-merge-cleanup(protocol only)

> Runtime 未启用。用户主动要求时按本节手动跑一次,trigger_source=manual。

**触发**:每 4 小时(`0 */4 * * *`)

**扫描**:
```bash
git branch --merged
git branch -vv
git status --short
```

**决策**:
- `no-op`:无需清理,或 PAUSE/节流命中
- `fix-proposed`:已删除符合规则的本地分支,`actions_taken` 记录删除数量
- `report-only`:只列出候选分支,未删除
- `escalated`:工作区脏状态、分支保护或删除规则冲突

**安全前置条件**:
- `git status --short` 必须为空,否则不删除,只 `report-only` 或 `escalated`
- 只允许删除本地分支,禁止删除远程分支
- 删除前必须确认目标分支不是当前分支,并且已合并到当前 HEAD

**允许删除**:
- 本地分支名以 `feature/` 或 `fix/` 开头
- 或 `git branch -vv` 显示远程状态为 `: gone]`
- 且该分支已合并到当前 HEAD
- 且该分支最后一次提交距离当前时间超过 7 天

**禁止删除**:
- `master` / `main`
- `release/*` / `prod/*` / `hotfix/*`
- 当前所在分支
- 未合并分支
- 任意远程分支

**节流**:scheduled 触发时,距离上次运行小于 4 小时则跳过并记录 `no-op`。

---

## 附录 B: Pattern 3 changelog-drafter(protocol only)

> Runtime 未启用。用户主动要求时按本节手动跑一次,trigger_source=manual。

**触发**:每周一 11am(`0 11 * * 1`)

**扫描**:
```bash
git describe --tags --abbrev=0
git log <last-tag-or-HEAD~10>..HEAD --pretty=format:"%h %s" --no-merges
```

如果没有 tag,使用 `HEAD~10..HEAD`;如果仓库不足 10 个提交,使用全部可用提交。

**决策**:
- `no-op`:没有可写入草稿的提交,或 PAUSE/节流命中
- `report-only`:已写入 `.harness/loop/changelog-draft.txt`
- `escalated`:版本号升级、breaking change 或发布策略需要人工决定

**自动动作**:
- 自上次 tag 后统计非 merge 提交
- 按关键词分类提交:
  - `[feat]` / `feat:` / `feature:` -> Features
  - `[fix]` / `fix:` -> Fixes
  - `[breaking]` / `breaking:` / `BREAKING CHANGE` -> Breaking Changes
- 其他 -> Other
- 将草稿写入 `.harness/loop/changelog-draft.txt`
- 同时生成 `.harness/loop/runs/<run_id-safe>-changelog-drafter.md`
- 同时更新 `.harness/loop/changelog-drafter-latest.md`

**输出格式**:
```markdown
## Unreleased

### Features
- abc123: add user authentication

### Fixes
- def456: fix login timeout

### Breaking Changes
- ghi789: remove deprecated API

### Other
- jkl012: update docs
```

**禁止动作**:
- 不创建 git tag
- 不发布 release
- 不修改 `CHANGELOG.md`

**节流**:scheduled 触发时,距离上次运行小于 7 天则跳过并记录 `no-op`。

---

## 附录 C: Pattern 4 dependency-sweeper(protocol only)

> Runtime 未启用。用户主动要求时按本节手动跑一次,trigger_source=manual。

**触发**:每周一 10am(`0 10 * * 1`)

**扫描**:
```bash
if [ -f package.json ]; then npm audit --json 2>/dev/null || true; fi
if [ -f package.json ]; then npm outdated --json 2>/dev/null || true; fi
```

**决策**:
- `no-op`:不存在 `package.json`、无漏洞/过期依赖,或 PAUSE/节流命中
- `report-only`:发现漏洞或过期依赖并写入 `.harness/loop/dependency-issues.txt`
- `escalated`:Critical/High 漏洞、major 升级或扫描命令异常

**自动动作**:
- Critical/High 漏洞:记录到 `.harness/loop/dependency-issues.txt`,`escalations` 至少记为 1,并升级
- Moderate/Low 漏洞:统计数量并记录
- Outdated 依赖:记录当前版本、wanted/latest、升级类型
- 不存在 npm 项目时跳过并记录 `no-op`
- 同时生成 `.harness/loop/runs/<run_id-safe>-dependency-sweeper.md`
- 同时更新 `.harness/loop/dependency-sweeper-latest.md`

**记录格式**:
```text
=== Dependency Scan <ISO时间> ===

Vulnerabilities:
- Critical: 0
- High: 1 (lodash < 4.17.21)
- Moderate: 3
- Low: 2

Outdated:
- webpack: 4.46.0 -> 5.0.0 (major)
- eslint: 7.32.0 -> 8.0.0 (major)

Action required: Upgrade lodash to 4.17.21 or later
```

**禁止动作**:
- 不自动运行 `npm install`
- 不修改 `package.json` / `package-lock.json`
- 不自动创建升级 PR

**节流**:scheduled 触发时,距离上次运行小于 7 天则跳过并记录 `no-op`。

---

## 附录 D: Harness 组件映射

loop 不是独立实现体;它复用 Harness 现有组件。

| 职责 | Harness 组件 |
| --- | --- |
| 调度和选择 pattern | `harness-autopilot` 或当前 Claude Code 会话 |
| 小修执行(仅 ≥ L2 时) | `harness-coder` |
| 风险评审 | `harness-reviewer` |
| 机械验证 | `harness-verifier` |
| 最终门禁 | `harness-gatekeeper` |

执行原则:
1. 默认无人值守执行
2. 同一时刻只运行一个 pattern
3. 做事的 agent 不能验证自己的工作;需要验证时交给 `harness-verifier` 或运行本文定义的校验命令
4. 只有安全、低风险、小范围动作允许自动执行(L1 阶段全部不允许)
5. 重大问题只升级,不自动修

---

## 附录 E: 调度器执行清单(14 步)

执行者读到本文件后,按以下顺序执行,不得要求用户人工确认,除非触发 §3.4 Human Gate:

1. 解析用户意图,确定 pattern 和 `trigger_source`
2. 如果用户要求自动调度,注册 CronCreate 任务(仅 runtime-enabled pattern)
3. 检查 `.harness/loop/PAUSE`;存在则写入 `no-op` 日志并停止动作
4. 检查每日运行次数预算;超限则写入 `budget-exceeded` 日志并停止动作
5. scheduled 触发时检查该 pattern 的时间节流;命中则写入 `no-op` 日志并停止动作
6. 执行该 pattern 的扫描命令或读取动作
7. 按 Classify 三级分类候选项
8. 按 Decide 选择 `outcome`
9. 在允许范围内自动执行动作(L1 daily-triage 永远不执行)
10. 重大问题只升级,不自动修
11. 同步写入 4 处证据(JSONL / 单次报告 / latest / progress)
12. 如有升级事项,更新 `.harness/feature_list.json`
13. 自动运行 `python .claude/scripts/loop-runs-validate.py`
14. 输出本次 run 摘要

---

## 附录 F: Pattern 依赖关系

- `daily-triage` 依赖:`.harness/feature_list.json`、`.harness/progress.txt`、`.harness/failure-log.jsonl`
- `post-merge-cleanup` 依赖:git 分支信息
- `changelog-drafter` 依赖:git 历史记录
- `dependency-sweeper` 依赖:npm 项目;没有 `package.json` 时必须跳过并记录 `no-op`
