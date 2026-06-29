# Loop Engineering 约束（Harness 本地项目版）

本文件是 Harness 的唯一 loop 协议源。任何 Claude Code / Harness 执行者只要识别到用户想启动、执行、注册、恢复、查看或调度 loop 功能，必须先读取本文件，然后完全按本文件执行。

目标：用户只需要说“执行 daily-triage”“启动 dependency-sweeper”或“注册 loop 自动调度”，执行者就自动完成读取协议、选择 pattern、调用 Harness 组件、执行动作、写日志、自检和输出摘要。除非触发本文定义的重大问题，否则不得要求用户介入。

---

## 入口意图

### 用户可能说法
以下说法都必须触发读取本文件：
- `执行 daily-triage`
- `执行 post-merge-cleanup`
- `执行 changelog-drafter`
- `执行 dependency-sweeper`
- `启动 daily-triage loop`
- `注册 loop 自动调度`
- `启动 loop`
- `跑一下 loop`
- `查看 loop 状态`

### 入口行为
- 用户说“执行/启动 <pattern-id>”：立即执行该 pattern 一次，`trigger_source` 记为 `manual`。如果用户使用“启动 loop”“循环执行”等措辞，还要确保该 pattern 的 scheduled CronCreate 任务已注册。
- 用户说“注册 loop 自动调度”：按本文 CronCreate 定义注册所有 pattern。
- 用户说“查看 loop 状态”：读取 `.harness/loop/loop-runs.jsonl`、`.harness/progress.txt` 和相关产物，输出最近状态，不做修改。

执行者不得让用户再手动检查日志。每次 run 结束后，执行者必须自动运行校验并输出结果摘要。

---

## 支持的 Pattern

- `daily-triage`
- `post-merge-cleanup`
- `changelog-drafter`
- `dependency-sweeper`

---

## Harness 组件映射

loop 不是独立实现体；它复用 Harness 现有组件。

| 职责 | Harness 组件 |
| --- | --- |
| 调度和选择 pattern | `harness-autopilot` 或当前 Claude Code 会话 |
| 小修执行 | `harness-coder` |
| 风险评审 | `harness-reviewer` |
| 机械验证 | `harness-verifier` |
| 最终门禁 | `harness-gatekeeper` |

执行原则：
1. 默认无人值守执行。
2. 同一时刻只运行一个 pattern。
3. 做事的 agent 不能验证自己的工作；需要验证时交给 `harness-verifier` 或运行本文定义的校验命令。
4. 只有安全、低风险、小范围动作允许自动执行。
5. 重大问题只升级，不自动修。

---

## 重大问题定义

遇到以下任一情况，必须停止自动修改，记录 `outcome: "escalated"`，写入 `.harness/progress.txt`，必要时写入 `.harness/feature_list.json` 的 `F-LOOP-ESCALATED-*` 条目：

- auth / security / encryption / permission / session 相关改动
- database schema / migration / public API contract 改动
- CI / deployment / Docker / infra 改动
- 修改核心协议或 Harness 规则文件
- 一次动作预计跨 5 个以上文件
- 工作区状态会导致误删、误覆盖或无法判断用户改动
- 分支保护、发布版本号、breaking change 需要人工决策
- Critical/High 漏洞或 major dependency upgrade 需要风险判断

除上述重大问题外，执行者应自动完成，不等待用户确认。

---

## 通用 Stop/Skip 规则

1. 如果 `.harness/loop/PAUSE` 存在，所有 pattern 停止动作，写一条 `outcome: "no-op"` 运行日志，并输出“loop paused”摘要。
2. scheduled 触发必须遵守 pattern 的时间节流。
3. manual 触发可绕过时间节流。
4. 因 PAUSE、节流或依赖缺失跳过时，也必须写日志，`items_found: 0`，`actions_taken: 0`。

---

## 日志 Schema

所有 pattern 运行后必须向 `.harness/loop/loop-runs.jsonl` 追加一行 JSONL：

```json
{"run_id":"<ISO时间>","pattern":"<pattern-id>","duration_s":<耗时>,"items_found":<N>,"actions_taken":<K>,"escalations":<L>,"tokens_estimate":<M>,"readiness_score":<0-100>,"outcome":"<outcome>","trigger_source":"<manual|scheduled|autopilot>"}
```

推荐额外写入 `artifact_path` 字段，指向本次运行的人类可读产物文件。旧记录可以不包含该字段，但新的 run 必须生成对应产物。

允许的 `outcome` 只使用现有 Harness 校验器支持的枚举：
- `no-op`: 已扫描，无需动作，或因 PAUSE/节流/依赖缺失跳过
- `report-only`: 只生成报告、草稿或候选清单
- `fix-proposed`: 已自动完成低风险小修或低风险清理
- `escalated`: 重大问题，需要人工处理
- `budget-exceeded`: 超出预算，停止动作

更细的状态用 `pattern`、`items_found`、`actions_taken`、`escalations` 和产物文件表达。

---

## 产物路径

- 运行日志：`.harness/loop/loop-runs.jsonl`
- 单次运行报告：`.harness/loop/runs/<run_id-safe>-<pattern-id>.md`
- 最近一次模式报告：`.harness/loop/<pattern-id>-latest.md`
- 人类可读进度：`.harness/progress.txt`
- 待办/升级事项：`.harness/feature_list.json`
- changelog 草稿：`.harness/loop/changelog-draft.txt`
- 依赖扫描报告：`.harness/loop/dependency-issues.txt`

---

## 运行产物约定

`loop-runs.jsonl` 只作为机器可读索引，不作为主要交付物。每次 pattern 运行结束后，必须生成一份 Markdown 运行报告：

```text
.harness/loop/runs/<run_id-safe>-<pattern-id>.md
```

其中 `run_id-safe` 是去掉冒号的 UTC 时间，例如 `20260625T074115Z`。同时复制或重写一份最近报告：

```text
.harness/loop/<pattern-id>-latest.md
```

运行报告默认使用中文撰写，除非字段名、命令、文件路径、错误码、JSON key、包名、API 名称等必须保留英文。不要把整份报告写成英文。

运行报告必须包含：

```markdown
# Loop 运行报告

- run_id:
- pattern:
- trigger_source:
- outcome:
- readiness_score:
- artifact_path:

## 扫描输入
- <读过的文件/命令>

## 发现
- <发现的问题、候选项或“未发现可处理事项”>

## 决策
- <为什么 no-op/report-only/fix-proposed/escalated>

## 动作
- <实际修改、生成的草稿、删除的分支，或“无动作”>

## 升级事项
- <升级事项和建议动作，或“无”>

## 校验
- loop-runs-validate: PASS|FAIL
- additional checks: <如适用>
```

即使 `outcome="no-op"`，也必须写报告。`no-op` 报告的价值是解释“为什么什么都没做”，避免只留下无法判断的 JSON 记录。

---

## 默认禁止修改

所有 pattern 默认禁止修改：
- `.harness/loop.md`
- `CLAUDE.md`
- `.claude/rules/*.md`
- `.claude/hooks/*.py`
- `.claude/scripts/harness-audit.py`
- `.claude/scripts/harness-self-test.py`
- `.claude/scripts/loop-runs-validate.py`

只有用户明确要求维护 loop 协议或校验器时，才允许修改 `.harness/loop.md` 或 `.claude/scripts/loop-runs-validate.py`。

---

## 预算规则

- 默认每日最多 24 次 loop run。
- 默认每次最多派生 3 个 sub-agent。
- 如果当日 `.harness/loop/loop-runs.jsonl` 已有 24 条记录，写入 `outcome: "budget-exceeded"` 并停止动作。
- 如果预计需要超过 3 个 sub-agent，优先降级为 `report-only` 或 `escalated`。

---

## 运行收尾

每次 pattern 执行结束后，执行者必须自动完成以下收尾，不需要用户手动检查：

1. 生成单次运行报告 `.harness/loop/runs/<run_id-safe>-<pattern-id>.md`。
2. 更新最近报告 `.harness/loop/<pattern-id>-latest.md`。
3. 写入 `.harness/loop/loop-runs.jsonl`，推荐包含 `artifact_path`。
4. 向 `.harness/progress.txt` 追加摘要：

```text
[LOOP-RUN <ISO时间>] pattern=<pattern-id> outcome=<outcome> acted=<K> escalated=<L>
```

5. 如果有重大问题，追加升级摘要：

```text
[LOOP-ESCALATED <ISO时间>] <ref>: <summary> -> <suggested_action>
```

6. 如果升级事项对应未完成工作，向 `.harness/feature_list.json` 新增虚拟功能：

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

7. 自动运行：

```bash
python .claude/scripts/loop-runs-validate.py
```

8. 向用户输出本次 run 摘要，并带上产物路径：

```text
[loop-<pattern-id>] run_id=<ISO时间> trigger=<manual|scheduled|autopilot>
  scanned:    <N>
  acted:      <K>
  escalated:  <L>
  outcome:    <outcome>
  artifact:   .harness/loop/runs/<run_id-safe>-<pattern-id>.md
  validation: PASS|FAIL
```

---

## Pattern 1: daily-triage

**触发**：每 10 分钟（`*/10 * * * *`）

**扫描**：
- `.harness/feature_list.json`
- `.harness/progress.txt`
- `.harness/failure-log.jsonl`
- `git log --oneline -10`

**产物**：
- `.harness/loop/runs/<run_id-safe>-daily-triage.md`
- `.harness/loop/daily-triage-latest.md`
- 如有升级事项，更新 `.harness/feature_list.json`

**决策**：
- `no-op`: 无可处理事项，或 PAUSE/节流命中
- `fix-proposed`: typo、文档小修、极小单文件文本修正
- `escalated`: 发现重大问题

**自动动作**：
- 自动处理 typo、文档修正、极小单文件文本修正
- 需要代码实现、auth/security/schema/CI/infra 的事项一律升级
- 小修后可调用 `harness-verifier` 或运行相关校验命令

**节流**：scheduled 触发时，距离上次 `daily-triage` 运行小于 10 分钟则跳过并记录 `no-op`。

---

## Pattern 2: post-merge-cleanup

**触发**：每 4 小时（`0 */4 * * *`）

**扫描**：
```bash
git branch --merged
git branch -vv
git status --short
```

**产物**：
- `.harness/loop/runs/<run_id-safe>-post-merge-cleanup.md`
- `.harness/loop/post-merge-cleanup-latest.md`
- 候选分支清单必须写入报告；只有真正删除分支时才记录 `actions_taken > 0`

**决策**：
- `no-op`: 无需清理，或 PAUSE/节流命中
- `fix-proposed`: 已删除符合规则的本地分支，`actions_taken` 记录删除数量
- `report-only`: 只列出候选分支，未删除
- `escalated`: 工作区脏状态、分支保护或删除规则冲突

**安全前置条件**：
- `git status --short` 必须为空，否则不删除，只 `report-only` 或 `escalated`
- 只允许删除本地分支，禁止删除远程分支
- 删除前必须确认目标分支不是当前分支，并且已合并到当前 HEAD

**允许删除**：
- 本地分支名以 `feature/` 或 `fix/` 开头
- 或 `git branch -vv` 显示远程状态为 `: gone]`
- 且该分支已合并到当前 HEAD
- 且该分支最后一次提交距离当前时间超过 7 天

**禁止删除**：
- `master` / `main`
- `release/*` / `prod/*` / `hotfix/*`
- 当前所在分支
- 未合并分支
- 任意远程分支

**节流**：scheduled 触发时，距离上次 `post-merge-cleanup` 运行小于 4 小时则跳过并记录 `no-op`。

---

## Pattern 3: changelog-drafter

**触发**：每周一 11am（`0 11 * * 1`）

**扫描**：
```bash
git describe --tags --abbrev=0
git log <last-tag-or-HEAD~10>..HEAD --pretty=format:"%h %s" --no-merges
```

如果没有 tag，使用 `HEAD~10..HEAD`；如果仓库不足 10 个提交，使用全部可用提交。

**决策**：
- `no-op`: 没有可写入草稿的提交，或 PAUSE/节流命中
- `report-only`: 已写入 `.harness/loop/changelog-draft.txt`
- `escalated`: 版本号升级、breaking change 或发布策略需要人工决定

**自动动作**：
- 自上次 tag 后统计非 merge 提交
- 按关键词分类提交：
  - `[feat]` / `feat:` / `feature:` -> Features
  - `[fix]` / `fix:` -> Fixes
  - `[breaking]` / `breaking:` / `BREAKING CHANGE` -> Breaking Changes
- 其他 -> Other
- 将草稿写入 `.harness/loop/changelog-draft.txt`
- 同时生成 `.harness/loop/runs/<run_id-safe>-changelog-drafter.md`
- 同时更新 `.harness/loop/changelog-drafter-latest.md`

**输出格式**：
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

**禁止动作**：
- 不创建 git tag
- 不发布 release
- 不修改 `CHANGELOG.md`

**节流**：scheduled 触发时，距离上次 `changelog-drafter` 运行小于 7 天则跳过并记录 `no-op`。

---

## Pattern 4: dependency-sweeper

**触发**：每周一 10am（`0 10 * * 1`）

**扫描**：
```bash
if [ -f package.json ]; then npm audit --json 2>/dev/null || true; fi
if [ -f package.json ]; then npm outdated --json 2>/dev/null || true; fi
```

**决策**：
- `no-op`: 不存在 `package.json`、无漏洞/过期依赖，或 PAUSE/节流命中
- `report-only`: 发现漏洞或过期依赖并写入 `.harness/loop/dependency-issues.txt`
- `escalated`: Critical/High 漏洞、major 升级或扫描命令异常

**自动动作**：
- Critical/High 漏洞：记录到 `.harness/loop/dependency-issues.txt`，`escalations` 至少记为 1，并升级
- Moderate/Low 漏洞：统计数量并记录
- Outdated 依赖：记录当前版本、wanted/latest、升级类型
- 不存在 npm 项目时跳过并记录 `no-op`
- 同时生成 `.harness/loop/runs/<run_id-safe>-dependency-sweeper.md`
- 同时更新 `.harness/loop/dependency-sweeper-latest.md`

**记录格式**：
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

**禁止动作**：
- 不自动运行 `npm install`
- 不修改 `package.json` / `package-lock.json`
- 不自动创建升级 PR

**节流**：scheduled 触发时，距离上次 `dependency-sweeper` 运行小于 7 天则跳过并记录 `no-op`。

---

## 自动调度注册

当用户说“注册 loop 自动调度”“启动 loop 自动循环”“启动所有 loop”时，执行者必须按以下 CronCreate 定义注册任务。注册后，后续 scheduled 触发必须重新读取本文件再执行对应 pattern。

### daily-triage
```yaml
name: harness-loop-daily-triage
schedule: "*/10 * * * *"
recurring: true
durable: false
prompt: |
  读取 .harness/loop.md。
  执行 daily-triage。
  trigger_source 必须是 scheduled。
  执行结束后自动写入 loop-runs.jsonl、progress.txt，运行校验，并输出摘要。
```

### post-merge-cleanup
```yaml
name: harness-loop-post-merge-cleanup
schedule: "0 */4 * * *"
recurring: true
durable: false
prompt: |
  读取 .harness/loop.md。
  执行 post-merge-cleanup。
  trigger_source 必须是 scheduled。
  执行结束后自动写入 loop-runs.jsonl、progress.txt，运行校验，并输出摘要。
```

### changelog-drafter
```yaml
name: harness-loop-changelog-drafter
schedule: "0 11 * * 1"
recurring: true
durable: false
prompt: |
  读取 .harness/loop.md。
  执行 changelog-drafter。
  trigger_source 必须是 scheduled。
  执行结束后自动写入 loop-runs.jsonl、progress.txt，运行校验，并输出摘要。
```

### dependency-sweeper
```yaml
name: harness-loop-dependency-sweeper
schedule: "0 10 * * 1"
recurring: true
durable: false
prompt: |
  读取 .harness/loop.md。
  执行 dependency-sweeper。
  trigger_source 必须是 scheduled。
  执行结束后自动写入 loop-runs.jsonl、progress.txt，运行校验，并输出摘要。
```

---

## 调度器执行清单

执行者读到本文件后，按以下顺序执行，不得要求用户人工确认，除非触发“重大问题定义”：

1. 解析用户意图，确定 pattern 和 `trigger_source`。
2. 如果用户要求自动调度，注册 CronCreate 任务。
3. 检查 `.harness/loop/PAUSE`；存在则写入 `no-op` 日志并停止动作。
4. 检查每日运行次数预算；超限则写入 `budget-exceeded` 日志并停止动作。
5. scheduled 触发时检查该 pattern 的时间节流；命中则写入 `no-op` 日志并停止动作。
6. 执行该 pattern 的扫描命令或读取动作。
7. 按该 pattern 的“决策”选择 `outcome`。
8. 在允许范围内自动执行动作。
9. 重大问题只升级，不自动修。
10. 写入 `.harness/loop/loop-runs.jsonl`。
11. 写入 `.harness/progress.txt`。
12. 如有升级事项，更新 `.harness/feature_list.json`。
13. 自动运行 `python .claude/scripts/loop-runs-validate.py`。
14. 输出本次 run 摘要。

---

## 状态查看

当用户说“查看 loop 状态”时，执行者读取：
- `.harness/loop/loop-runs.jsonl`
- `.harness/progress.txt`
- `.harness/loop/changelog-draft.txt`（若存在）
- `.harness/loop/dependency-issues.txt`（若存在）

然后输出：
- 最近 5 次 loop run
- 当前是否 PAUSE
- 最近一次升级事项
- 最近一次校验状态
- 各 pattern 最近运行时间

状态查看不得修改任何文件。

---

## Pattern 依赖关系

- `daily-triage` 依赖：`.harness/feature_list.json`、`.harness/progress.txt`、`.harness/failure-log.jsonl`
- `post-merge-cleanup` 依赖：git 分支信息
- `changelog-drafter` 依赖：git 历史记录
- `dependency-sweeper` 依赖：npm 项目；没有 `package.json` 时必须跳过并记录 `no-op`
