# Loop Engineering 约束(Harness 实现)

> **本文件是 Loop Engineering(https://github.com/cobusgreyling/loop-engineering)特有功能的 Harness 单一约束文件**。
>
> 调度器(`harness-autopilot`)读取本文件后,按其中的协议派发到 Harness 现有 agents(`harness-coder` / `harness-reviewer` / `harness-verifier` / `harness-gatekeeper`)执行。
>
> 本文件**不是独立模块** —— 所有执行体复用 Harness 已有 agent 体系,本文件只提供**协议约束**(prompt-level),相当于 Loop 项目里的 `LOOP.md` + `STATE.md` + `loop-budget.md` + `loop-run-log.md` + `skills/loop-triage/SKILL.md` 五个文件合并为一个。
>
> 对比分析见 [`docs/loop-to-harness-mapping.md`](../docs/loop-to-harness-mapping.md)。

---

## 1. 触发条件(谁/何时读这个文件)

| 触发源 | 触发动作 | 由谁读 |
|--------|----------|--------|
| `CronCreate` 调度到时 | 读取本文件 → 按 §3 派发 | `harness-autopilot` |
| 用户运行 `/harness-status --loop` | 读取本文件 → 跑一次 `daily-triage` | `harness-autopilot` |
| 用户运行 `/loop-triage`(手动) | 同上 | `harness-autopilot` |
| `.harness/loop/PAUSE` 文件存在 | **立即退出,不派发** | `harness-autopilot`(派发前检查) |

---

## 2. 5 个循环模式(对照 Loop `LOOP.md` 5 个活跃循环)

每个模式字段对齐 Loop `patterns/registry.yaml` 的 13 字段;新增 `executor` / `verifier` 字段绑定 Harness agent。

### 2.1 `daily-triage`(P5,完整实现 —— Phase 0 试点)

```yaml
id: daily-triage
name: Daily Triage
cadence: "0 9 * * *"           # 每天 09:00 本地(对照 Loop 1d-2h)
risk: low
tools: [claude-code, read, grep, jq, git]
skills: [loop-triage, minimal-fix]
state:
  human_readable: .harness/progress.txt       # 对应 Loop STATE.md
  machine_readable: .harness/feature_list.json
phases: [scan, cluster, rank, act, escalate, log, state-update]
human_gates: [design-decisions, multi-file-refactors]
token_cost: low
executor: harness-coder        # 由 coder 执行 ACT 阶段
verifier: harness-verifier     # 由 verifier 校验产物
```

### 2.2 `ci-sweeper`(P1,stub —— Phase 1 实现)

```yaml
id: ci-sweeper
cadence: "0 * * * *"           # 每小时
risk: low
tools: [gh, claude-code, read]
phases: [sweep, classify, propose-fix, escalate]
human_gates: [design-decisions, infra-changes]
executor: harness-reviewer
verifier: harness-verifier
_status: stub
```

### 2.3 `pr-babysitter`(P2,stub —— Phase 1 实现)

```yaml
id: pr-babysitter
cadence: "*/30 * * * *"        # 每 30 分钟
risk: low
phases: [watch, bump, summarize, escalate]
human_gates: [design-decisions, cross-team-api]
executor: harness-reviewer
verifier: harness-verifier
_status: stub
```

### 2.4 `dependency-sweeper`(P3,stub —— Phase 2 实现)

```yaml
id: dependency-sweeper
cadence: "0 6 * * *"           # 每天 06:00
risk: medium
phases: [audit, classify, bump-trivial, escalate]
human_gates: [design-decisions, data-migrations, infra-changes]
executor: harness-coder
verifier: harness-verifier
_status: stub
```

### 2.5 `post-merge-cleanup`(P4,stub —— Phase 2 实现)

```yaml
id: post-merge-cleanup
cadence: "trigger"             # 触发式(post-merge hook)
risk: low
phases: [detect-merge, cleanup-state, archive-plans, refresh-contracts]
human_gates: [design-decisions, cross-team-api]
executor: harness-initializer
verifier: harness-verifier
_status: stub
```

### 优先级链(冲突解析)

```
ci-sweeper (P1) → pr-babysitter (P2) → dependency-sweeper (P3)
                                            ↓
                post-merge-cleanup (P4) → daily-triage (P5)
```

同一时间窗多 pattern 待跑时,按链降序;高优先级超时**不**抢占低优先级;单一时刻只跑 1 个(对照 worktree 隔离)。

---

## 3. 7 步执行协议(对照 Loop `skills/loop-triage/SKILL.md`)

调度器派发后,由 `executor` agent(默认 `harness-coder`)按以下 7 步顺序执行,不可跳过。

### Step 1 — SCAN(扫描信号源)

读取以下信号源,**只看接口与状态,不读实现细节**:

| 信号源 | 路径 | 用途 |
|--------|------|------|
| 进度笔记 | `.harness/progress.txt` | 上次跑到哪儿(对应 Loop STATE.md) |
| 功能列表 | `.harness/feature_list.json` 中 `passes=false` 项 | 未完成的功能(对应 STATE.md high_priority) |
| 失败日志 | `.harness/failure-log.jsonl` 最近 7 天 | 重复失败(对应 STATE.md recent_noise) |
| 提交历史 | `git log --oneline -10` | 上次 loop 后的变化 |
| 预算余量 | 见 §5 预算约束 | **超支则跳到 Step 6** |

**预算检查**:若 `loop-runs.jsonl` 中今日 `run_id` 条数 ≥ `daily_max_runs`,**立即**跳到 Step 6,`outcome="budget-exceeded"`。

### Step 2 — CLUSTER(聚类)

按主题聚类:
- 失败模式(`failure-log.jsonl` 重复 error type)
- 未决问题(`feature_list.json` 中 `passes=false` 且 7 天未变)
- 噪声候选(反复出现但人工标 `notes` 为"忽略"的)
- 预算预警(token 消耗 > 80% 日上限)

### Step 3 — RANK(排序)

每条打分 0-100(`readiness_score`):
- 紧急度 40%(deadline / 阻塞下游)
- 可解度 30%(能否 minimal-fix)
- 风险 20%(触发 human_gates 则降权到 0)
- 新鲜度 10%(24h 内加分)

取 top 3,其余写 `feature_list.json` 的 `notes`(对应 Loop watch_list)。

### Step 4 — ACT(由 harness-coder 执行,带 maker/checker 分离)

**前置检查(对照 §6 denylist + §7 human_gates,全部通过才执行)**:
1. 改动文件**不在** §6 denylist 中
2. 改动**不触发**任何 human_gates
3. 改动**跨文件数 < 5**
4. 改动**仅限** minimal-fix(typo / 依赖补丁 / 文档修正)

**执行**:
- 用 `Agent` 工具调用 `subagent_type=harness-coder`,TDD 12 步协议
- coder 完成后,由 `harness-verifier` 校验(maker/checker 分离,见 §8)
- coder **不得**调用 verifier 逻辑自评

**禁止**:
- ❌ 跨模块重构 / 数据库 schema 变更 / auth 改动 / 触碰 denylist

### Step 5 — ESCALATE(升级到 Harness 已有体系)

对未在 Step 4 处理的条目:
1. 在 `feature_list.json` 新增虚拟功能:
   ```json
   {
     "id": "F-LOOP-ESCALATED-001",
     "description": "[LOOP-ESCALATED] <ref>: <summary>",
     "passes": false,
     "notes": "suggested_action=<action>; source_pattern=<id>",
     "depends_on": []
   }
   ```
2. 在 `progress.txt` 追加:`[LOOP-ESCALATED <ISO 8601>] <ref>: <summary> -> <action>`
3. 用户输出显示 WARN:`[ESCALATED] <ref>: <summary>`
4. **不创建 GitHub Issue**(对照 Loop:loop 用 GH issue,harness 用 feature_list.json 虚拟条目;若需 GH issue 由人工手动创建)

### Step 6 — LOG(写入 loop-runs.jsonl)

向 `.harness/loop/loop-runs.jsonl` 追加一条 JSON(字段见 §9):

```json
{"run_id":"<ISO 8601>","pattern":"<id>","duration_s":<int>,"items_found":<int>,"actions_taken":<int>,"escalations":<int>,"tokens_estimate":<int>,"readiness_score":<int>,"outcome":"<enum>","trigger_source":"<manual|scheduled|autopilot>"}
```

写入后修剪:`run_id` 超 30 天的条目移除。

### Step 7 — STATE-UPDATE(刷新 Harness 已有体系)

**同时**刷新两个已有文件:
1. `.harness/progress.txt`:追加 `[LOOP-RUN <ISO 8601>] pattern=<id> outcome=<outcome> acted=<K> escalated=<L>`
2. `.harness/feature_list.json`:Step 4 修复 → `passes=true`;Step 5 升级 → 新增虚拟条目

**同步验证**:

```bash
LAST_PROGRESS=$(grep '\[LOOP-RUN' .harness/progress.txt | tail -1 | grep -oE '[0-9T:-]+Z' | head -1)
LAST_LOG=$(jq -r 'select(.pattern=="<id>") | .run_id' .harness/loop/loop-runs.jsonl | tail -1)
[ "$LAST_PROGRESS" = "$LAST_LOG" ] || echo "SYNC FAIL"
```

---

## 4. Worktree 隔离(对照 Loop 物理隔离)

每个 pattern 运行在独立 git worktree(对照 Loop 原文):

```bash
git worktree add .harness/loop/runs/<run_id> master
# ... pattern 执行 ...
# 验证器拒绝或人类升级后:
git worktree remove --force .harness/loop/runs/<run_id>
```

**Harness 分支差异**:Loop 从 `main` 派生;Harness 从 `master` 派生(见 `CLAUDE.md` 项目约定)。语义一致。

---

## 5. 预算约束(对照 Loop `loop-budget.md`)

### 三维度预算表

| 维度 | 字段 | 默认 | 检查时机 |
|------|------|------|----------|
| 每日运行数 | `daily_max_runs` | 24 | autopilot 派发前查 `loop-runs.jsonl` 当日条目数 |
| 每日 token 数 | `daily_max_tokens` | 1,200,000 | autopilot 派发前累计当日 tokens_estimate |
| 每次运行 sub-agent 数 | `max_subagent_spawns_per_run` | 3 | coder/reviewer/verifier 总和 ≤ 3 |

可在 `.harness/config/harness.json` 新增 `loop.budget` 覆盖默认值(可选)。

### 滑动窗口(防单小时爆量)

| 窗口 | 上限 |
|------|------|
| 1h | 6 runs |
| 6h | 12 runs |
| 24h | 24 runs |

### 超支三步动作(对照 Loop 原文)

| 步骤 | 动作 |
|------|------|
| 1. 暂停 | `progress.txt` 追加 `[BUDGET-HALT]` 行,停止派发下一个 pattern |
| 2. 记录 | `loop-runs.jsonl` 追加 `outcome="budget-exceeded"` 条目 |
| 3. 通知 | `feature_list.json` 新增虚拟条目 `F-LOOP-BUDGET-EXCEEDED`,在 `/harness-status` 可见 |

### 停止开关(PAUSE 文件,对照 Loop `loop-pause-all` tag)

```bash
# autopilot 派发前必须检查
if [ -f .harness/loop/PAUSE ]; then
    echo "[LOOP-PAUSED] stop switch active, skip pattern dispatch"
    exit 0
fi
```

| Loop | Harness |
|------|---------|
| 仓库打 `loop-pause-all` tag | `.harness/loop/PAUSE` 文件存在即激活 |
| 调度器读 tag 后跳过 | autopilot 检查文件存在则拒绝派发 |
| 用户删 tag 恢复 | `rm .harness/loop/PAUSE` 恢复 |

### 边界声明(硬中断不可复现)

| 维度 | Loop(GH Actions cancel) | Harness(prompt-level) |
|------|------------------------|----------------------|
| 中断时机 | token 超阈值时进程被 kill | Agent 收到 prompt 警告后**自觉**停止 |
| 是否可绕过 | ❌ 进程级强制 | ⚠️ 依赖 prompt 遵守,model 漂移可能忽略 |
| 残留成本 | 仅已消耗 token | 已消耗 + 可能继续派生的 sub-agent |

**这是边界,不是缺陷**:Harness 作为被 Claude Code 调度的对象,无 kill 权限;Loop 作为 GH Actions 调度器,有 cancel 权限。

**缓解**:预扣预算(派发前写"预留条目")+ 滑动窗口 + CI 三方监控(若接入 CI)。

---

## 6. Path Denylist(对照 Loop 安全规则)

**永远禁止** loop 自动修改的路径(所有 pattern 共享):

| 类别 | 路径 | 原因 |
|------|------|------|
| 展示层 | `web/**/*.css`、`web/**/*.html`、`web/**/*.tsx` | Loop 不做 UI 美学判断 |
| 宪法 | `CLAUDE.md`、`.claude/rules/*.md`、`.harness/context/L1-core.md` | 不能让 loop 改自己的"宪法" |
| 评分逻辑 | `.claude/scripts/harness-audit.py`、`harness-self-test.py`、`.claude/hooks/*.py` | maker/checker 腐败:被评分者不能改评分逻辑 |

**检查时机**:Step 4 ACT 前必须对改动文件列表跑 denylist 匹配,命中则 escalate 不 act。

---

## 7. Human Gates(对照 Loop 6 类强制升级)

| Gate ID | 触发条件 | Harness 升级动作 |
|---------|----------|------------------|
| `design-decisions` | 多等价方案选择 | 升级到 `feature_list.json` 虚拟条目,等用户决定 |
| `multi-file-refactors` | 单次改动跨 ≥ 5 文件 或 ≥ 3 模块 | 升级到 `/harness-code` 显式分批 |
| `data-migrations` | schema 变更 / 数据迁移 / 字段重命名 | **禁止 loop 执行**,必须人工 `/harness-analyze` |
| `infra-changes` | CI / Dockerfile / 部署脚本 / `.github/workflows/` 改动 | 升级到人工评审 |
| `auth-changes` | 认证 / 授权 / 加密 / session 代码 | **禁止 loop 执行**(对照 `security-hardening.md` A07) |
| `cross-team-api` | 公共 API 契约变更 | 升级到 cross-team review |

**Harness 模式差异声明**:Loop 的 Human Gates 是绝对硬规则;Harness `/harness-autopilot` 在 `autopilot.auto_commit=true` 时会跳过 `design-decisions` 和 `multi-file-refactors`(假设用户已通过 `/harness-init` 完成设计决策)。**Path Denylist 在所有模式下都生效**,这是不可妥协的红线。

---

## 8. Maker/Checker 分离(对照 Loop 核心原则)

> "The implementer must never grade its own homework."

| 角色 | Harness agent | 禁止行为 |
|------|---------------|----------|
| Implementer | `harness-coder` | ❌ 不可调用 `harness-verifier` 逻辑自评 |
| Reviewer | `harness-reviewer` | ❌ 不可同时担任同一功能的 coder |
| Verifier | `harness-verifier` | ❌ 不可改 `feature_list.json` 的 `passes` 字段 |
| Gatekeeper | `harness-gatekeeper` | ❌ 不可执行任何编码动作 |

---

## 9. Run-Log Schema(对照 Loop `loop-run-log.md`)

`.harness/loop/loop-runs.jsonl` 每行一条 JSON,字段:

| 字段名 | 类型 | Loop 原文 | Harness 实现 | 等价性 |
|--------|------|-----------|--------------|--------|
| `run_id` | string (ISO 8601) | ✓ | ✓ 完全一致 | 100% |
| `pattern` | string | ✓ | ✓ 完全一致 | 100% |
| `duration_s` | integer | ✓ | ✓ 完全一致 | 100% |
| `items_found` | integer | ✓ | ✓ 完全一致 | 100% |
| `actions_taken` | integer | ✓ | ✓ 完全一致 | 100% |
| `escalations` | integer | ✓ | ✓ 完全一致 | 100% |
| `tokens_estimate` | integer | ✓ | ✓ 完全一致 | 100% |
| `readiness_score` | integer (0-100) | ✓ | ✓ 完全一致 | 100% |
| `outcome` | enum | `report-only\|fix-proposed\|escalated\|no-op` | 扩展为 5 值(加 `budget-exceeded`) | 扩展等价 |
| `workflow_run` | string | ✓ GH Actions run id | 改名 `trigger_source`,值 `manual\|scheduled\|autopilot` | 语义等价 |

**字段重命名说明**:Loop 用 GH Actions `workflow_run` ID 追踪触发源;Harness 没强绑 GH Actions,改名为语义中性的 `trigger_source`。**软等价**:满足"谁触发的"查询需求,但缺 GH Actions 深度溯源。

**机械化校验(由 `harness-verifier` 执行)**:

> **工具选择**:优先用 `jq`(简洁);若环境无 `jq`(如最小化 Windows / 部分容器),用 Python 备用脚本。两套等价,verifier 任选其一执行通过即可。

**jq 版本**(若系统装有 jq):

```bash
jq -c '.' .harness/loop/loop-runs.jsonl > /dev/null
jq -e '.run_id and .pattern and .duration_s and .items_found and .actions_taken and .escalations and .tokens_estimate and .readiness_score and .outcome and .trigger_source' .harness/loop/loop-runs.jsonl > /dev/null
jq -e '.outcome | IN("report-only","fix-proposed","escalated","no-op","budget-exceeded")' .harness/loop/loop-runs.jsonl > /dev/null
jq -e '.trigger_source | IN("manual","scheduled","autopilot")' .harness/loop/loop-runs.jsonl > /dev/null
```

**Python 备用版本**(无 jq 时使用,跨平台,Windows 控制台需要 `chcp 65001` 或 `PYTHONIOENCODING=utf-8` 避免中文乱码):

```python
# .claude/scripts/loop-runs-validate.py
import json, sys, os

REQUIRED_FIELDS = ['run_id','pattern','duration_s','items_found',
                   'actions_taken','escalations','tokens_estimate',
                   'readiness_score','outcome','trigger_source']
OUTCOME_ENUM = {'report-only','fix-proposed','escalated','no-op','budget-exceeded'}
SOURCE_ENUM = {'manual','scheduled','autopilot'}

path = '.harness/loop/loop-runs.jsonl'
if not os.path.exists(path):
    print(f'PASS: {path} 不存在或为空(无运行记录,免校验)')
    sys.exit(0)

errors = []
with open(path, 'r', encoding='utf-8') as f:
    for i, line in enumerate(f, 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)  # 校验 JSON 合法性
        except json.JSONDecodeError as e:
            errors.append(f'[{i}] JSON 不合法: {e}')
            continue
        missing = [k for k in REQUIRED_FIELDS if k not in obj]
        if missing:
            errors.append(f'[{i}] 缺字段: {missing}')
        if obj.get('outcome') not in OUTCOME_ENUM:
            errors.append(f'[{i}] outcome 不在枚举内: {obj.get("outcome")}')
        if obj.get('trigger_source') not in SOURCE_ENUM:
            errors.append(f'[{i}] trigger_source 不在枚举内: {obj.get("trigger_source")}')

if errors:
    for e in errors:
        print(f'FAIL: {e}')
    sys.exit(1)
print(f'PASS: 全部 {sum(1 for _ in open(path, encoding="utf-8") if _.strip())} 条记录字段完整、枚举合法')
```

**调用**:`python .claude/scripts/loop-runs-validate.py` → exit code = 0 通过。

预期(`jq` 或 `python` 任一):`exit code = 0` 通过。

---

## 10. 无自动合并规则(对照 Loop 永不自动合并)

| 改动类型 | Loop | Harness |
|----------|------|---------|
| Trivial 依赖补丁(`npm audit fix`、renovate minor) | ✓ 自动合并 | ✓ 自动合并(`autopilot.auto_commit=true`) |
| 文档 typo | ✓ 自动合并 | ✓ 自动合并 |
| 任何代码逻辑变更 | ❌ 升级到人 | ❌ 升级到人(对照 `pipeline-gates.md` 回滚表) |
| Auth/Security 相关 | ❌ 升级到人 | ❌ **绝对禁止**(对照 `security-hardening.md` A07) |

---

## 11. 输出格式(用户可见)

每次 pattern 运行后输出:

```
[loop-<pattern-id>] run_id=<ISO 8601> trigger=<manual|scheduled|autopilot>
  scanned:    <N> signals from 5 sources
  clustered:  <M> clusters
  ranked:     top-3 readiness: [<score1>, <score2>, <score3>]
  acted:      <K> small wins (executor=harness-coder, verifier=harness-verifier)
  escalated:  <L> items to feature_list.json (F-LOOP-ESCALATED-*)
  budget:     today=<X>/<daily_max_runs> runs, <Y>/<daily_max_tokens> tokens
  outcome:    <report-only|fix-proposed|escalated|no-op|budget-exceeded>
```

---

## 12. 失败模式与处理

| 失败模式 | 处理 |
|----------|------|
| Step 1 读不到 `feature_list.json` | 跳过该信号源,继续(项目未 `/harness-init` 时常见) |
| Step 1 预算已超 | 直接跳 Step 6,`outcome="budget-exceeded"` |
| Step 4 `harness-coder` 失败 | 不计入 `actions_taken`,在 `escalations` 中 +1 |
| Step 6 写 `loop-runs.jsonl` 失败 | 中止,用户输出 ERROR |
| Step 7 同步验证失败 | 重写 `progress.txt` 最后一条以 `loop-runs.jsonl` 为准 |

---

## 13. 调度器执行清单(`harness-autopilot` 读到这里时按此跑)

```
1. 检查 .harness/loop/PAUSE 是否存在 → 存在则退出
2. 读取 .harness/loop.md 全文(本文件)
3. 按当前时间匹配 §2 中 cadence,选 pattern
4. 检查 §5 预算:今日 runs / tokens / subagents 是否超 → 超则跳 §5 超支动作
5. 创建 worktree(§4)
6. 派发到 pattern.executor(默认 harness-coder)
7. executor 按 §3 七步执行
8. 完成后由 pattern.verifier(默认 harness-verifier)校验
9. 校验失败 → 清理 worktree,在 feature_list.json 新增 F-LOOP-FAILED-* 条目
10. 校验通过 → 合并回主分支(若 §10 允许自动合并),清理 worktree
11. 由 harness-gatekeeper G1-G5 做最终门禁检查
```

---

## 14. 三层锚定判定总览

| Loop 特有功能 | 在本文件哪节 | 复现判定 |
|---------------|--------------|----------|
| F1 模式注册表 | §2 | ✓ 完全可复现(13 字段 100% 对齐) |
| F2 循环协议 + 7 步 SKILL | §2 + §3 | ✓ 可复现且超越(由 Harness agents 执行) |
| F3 状态契约 | §3 Step 1/7 | ✓ 无需补丁(复用 progress.txt + feature_list.json) |
| F4 移交规则 | §6 + §7 | ✓ 无需补丁(复用 pipeline-gates.md + gatekeeper) |
| F5 预算守卫 | §5 | ⚠️ 软预算(硬中断是边界,不是缺陷) |
| F6 证据轨迹 | §9 | ✓ 可复现(字段对齐 + outcome 枚举扩展) |

**Loop 角色 → Harness Agent 映射**(100% 复用):

| Loop 角色 | Harness agent |
|-----------|---------------|
| Implementer | `harness-coder` |
| Reviewer | `harness-reviewer` |
| Verifier | `harness-verifier` |
| Gatekeeper | `harness-gatekeeper` |
| Scheduler | `harness-autopilot` + Claude Code `CronCreate` |
| Initializer | `harness-initializer` |
| Owner | `harness-owner` |

---

## 15. 验证策略(T1-T6 端到端测试,Phase 1 执行)

| 测试 | 目标 | 通过条件 |
|------|------|----------|
| T1 | loop-triage 能被 autopilot 调度并产出 7 步结果 | 输出含 §11 全部 7 段 |
| T2 | `loop-runs.jsonl` 字段符合 §9 schema | §9 的 4 条 jq 命令 exit code = 0 |
| T3 | §5 三维度预算检查生效 | autopilot 派发前能读 budget 字段 |
| T4 | PAUSE 停止开关生效 | `.harness/loop/PAUSE` 存在时 autopilot 拒绝派发 |
| T5 | 硬预算中断(**预期失败**) | 记录为边界 —— 无 GH Actions cancel 能力 |
| T6 | maker/checker 分离 | coder 与 verifier 是不同 agent(已由 Harness 架构保证) |

---

> **使用方式**:`harness-autopilot` 在每次 loop 触发时读取本文件 §1-§13,按其中的协议派发执行。所有约束都在本文件内,不需要再读其他 loop 相关文件。
