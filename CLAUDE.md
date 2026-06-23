# Harness 工程项目

> 本文件为 Claude Code 在此仓库中处理代码时提供指导。

## 项目概览

Harness 工程系统 v1.3 —— 为 Claude Code 构建的多 Agent 编码流水线。

技术栈:TypeScript / Node.js / npm

## Harness 索引(是地图,不是百科全书)

### Agents
| Agent | 路径 | 职责 |
|-------|------|------|
| Owner | .claude/agents/harness-owner.md | 编排中枢,6 阶段分派 |
| Initializer | .claude/agents/harness-initializer.md | 项目引导,创建 feature_list.json |
| Coder | .claude/agents/harness-coder.md | 12 步编码协议,TDD 驱动,含跨文件一致性保护 |
| Reviewer | .claude/agents/harness-reviewer.md | 三阶段评审,严重级别评级(只读) |
| Verifier | .claude/agents/harness-verifier.md | 8 阶段质量门禁流水线(含一致性检查) |
| Gatekeeper | .claude/agents/harness-gatekeeper.md | 阶段进入评估 G1-G5,含 G2 一致性快检(只读) |
| Autopilot | .claude/agents/harness-autopilot.md | 全自动执行:初始化→编码→评审→验证→交付 |

### 命令
| 命令 | 描述 |
|------|------|
| `/harness-init [description]` | 初始化项目,生成 feature_list.json |
| `/harness-analyze [description]` | 阶段 1:需求分析 |
| `/harness-code [--feature F001]` | 阶段 2+3:规划 + 编码 |
| `/harness-review [--feature F001]` | 阶段 4:评审检查 |
| `/harness-verify` | 阶段 5:验证通过 |
| `/harness-status [--verbose]` | 进度仪表盘 |
| `/harness-save` | 保存会话状态 |
| `/harness-resume [--latest]` | 恢复会话 |
| `/harness-autopilot [project description]` | 全自动执行,无需人工介入 |
| `/harness-self-test` | Harness 框架自检(6 阶段机械化验证,可执行脚本版) |
| `/harness-daily-triage` | 每日分诊(只读):读取状态、分析问题、给建议、写回 STATE.md(不修改源码、不调用 autopilot) |

### 状态文件
| 文件 | 描述 |
|------|------|
| .harness/feature_list.json | 主任务跟踪器(JSON,模型不会意外修改) |
| .harness/progress.txt | 跨会话进度笔记(只追加) |
| .harness/config/harness.json | 质量门禁、流水线参数、autopilot 配置 |
| .harness/shared_dependencies.md | 跨功能共享契约(类型定义、API 契约) |
| .harness/repomap.md | ~~已移除~~ repomap 功能由 shared_dependencies.md + consistency-check.py 取代 |
| STATE.md(项目根) | 每日分诊状态:当前阶段、High Priority、Watch List、是否需人工介入(运行时,已 gitignore) |
| daily-triage-log.md(项目根) | 每日分诊追加日志:每轮 Read/Observed/Decided/Suggested Next/Wrote Back(运行时,已 gitignore) |
| CONTINUE.md(项目根) | 会话级交接笔记:Claude 每次会话开始读、结束前更新(运行时,已 gitignore) |
| patterns/daily-triage.md | 每日分诊模式说明:Phase 1 report-only 边界、人工介入点、失败模式 |

### 脚本(v1.3 新增)
| 脚本 | 描述 |
|------|------|
| .claude/scripts/harness-self-test.py | 框架自检脚本(`--json` 输出机器可读结果) |
| .claude/scripts/benchmark-runner.py | 基准测试回归运行器(`verify`/`list`/`stats`) |
| .claude/scripts/trajectory.py | 结构化轨迹记录模块(JSONL 格式) |
| .claude/scripts/harness-audit.py | 7 维度框架评分(工具覆盖/上下文效率/质量门禁/记忆持久化/评估覆盖/安全防护/成本效率) |
| .claude/scripts/failure-log-manager.py | failure-log 归档、聚合与滑动窗口管理(`tail`/`archive`/`summary`/`clean`) |

### 基准测试(v1.3 新增)
| 文件 | 描述 |
|------|------|
| .harness/benchmarks/todo-benchmark.json | TypeScript/Express/Next TODO 全栈(8 个功能) |
| .harness/benchmarks/knowledge-discovery.json | FastAPI/Next 知识发现应用(12 个功能) |
| .harness/trajectories/*.jsonl | 轨迹记录(每次运行的结构化事件) |

### 规则
| 规则 | 描述 |
|------|------|
| .claude/rules/pipeline-gates.md | 流水线门禁规则 |
| .claude/rules/coding-invariants.md | 编码硬约束 |
| .claude/rules/context-budget.md | 上下文预算规则 |
| .claude/rules/error-handling.md | 统一错误处理规则 |
| .claude/rules/security-hardening.md | 安全加固规则(OWASP Top 10) |

### Hooks(v1.2 新增)
| Hook | 描述 |
|------|------|
| .claude/hooks/consistency-check.py | 跨文件一致性校验(import 路径、模型字段名、构造函数参数、类型导入) |
| .claude/hooks/smoke-test.py | 运行时冒烟测试 |
| .claude/hooks/security-scan.py | 安全模式扫描 |
| .claude/hooks/diff-stat.py | 改动范围统计 |

### 语言 Profile(v1.3 新增)
| 语言 | 配置键 | 包含 |
|------|--------|------|
| TypeScript | `language_profiles.typescript` | build/typecheck/lint/test 命令、骨架模板、覆盖率排除规则 |
| Python | `language_profiles.python` | py_compile/mypy/ruff/pytest 命令、骨架模板 |
| Go | `language_profiles.go` | go build/vet/test 命令、骨架模板 |

Initializer 从 `harness.json` 读取 `project.language` 以选择对应 profile,自动配置门禁命令和项目骨架。

## 6 阶段流水线

```
Phase 1: Requirement Analysis → Phase 2: Auto Planning → Phase 3: Coding Implementation (TDD)
                                            ↓
Phase 6: Delivery Confirmation ← Phase 5: Verification Pass ← Phase 4: Review Check
```

## 分层上下文加载

| 层 | 文件 | 加载时机 |
|------|------|---------|
| L1 常驻 | `.harness/context/L1-core.md` | 每个会话自动加载(被本文件引用) |
| L2 需求分析 | `.harness/context/L2-analyze.md` | 进入阶段 1(需求分析)时加载 |
| L2 编码 | `.harness/context/L2-coding.md` | 进入阶段 2-3(编码)时加载 |
| L2 评审 | `.harness/context/L2-review.md` | 进入阶段 4(评审)时加载 |
| L3 深度 | `.harness/context/L3-deep/*.md` | Agent 判断需要时按需加载 |

## 核心约束

- 一次只处理一个功能
- 实现前先写测试(TDD RED → GREEN)
- feature_list.json 只能修改 `passes` 和 `notes` 字段
- 所有质量门禁须机械化验证(exit code = 0)
- 评审回环上限:分析 3 轮,编码 2 轮
- Gatekeeper 进入评估不可跳过(G1-G5 必须全部 PASS)
- 上下文窗口填充率控制在 40% 以下
- Autopilot 总上限 12 个功能,每批 8 个功能,超出时自动分批

## 会话连续性(CONTINUE.md)

每次会话**开始时**:
1. 读取项目根的 `CONTINUE.md`(若存在)
2. 按"下一步具体动作"继续干活;若用户指派新任务,先在 CONTINUE.md 更新"当前任务"章节

每次会话**结束前**(用户说"休息"/"明天继续"/"今天就到这",或即将结束):
1. 更新 `CONTINUE.md` 的所有章节
2. "下一步具体动作"必须具体到可立即执行(如"在 `src/services/userService.ts:15` 实现 `registerUser()"),不可写"继续编码"这类模糊话
3. "Last updated" 改为当前 UTC 时间(`date -u +"%Y-%m-%dT%H:%M:%SZ"`)
4. "已完成步骤"保留最近 1-3 条,旧的可以删

**不更新 CONTINUE.md = 下次会话 Claude 不知道接着干什么**。

与 STATE.md 的区别(避免混淆):
- `STATE.md` = 项目客观状态(由 `/harness-daily-triage` 命令写,覆盖式) — 回答"项目到哪一步了"
- `CONTINUE.md` = 会话级交接笔记(由 Claude 主动更新,覆盖式) — 回答"上次 Claude 干到哪个动作、下次从哪继续"

## 编码规范
1. 编码前先思考
不要急于下结论。不要掩饰困惑。要把权衡讲清楚。

实现之前:
清晰陈述你的假设。如果不确定,就问。
如果存在多种解读,要提出来 —— 不要默默替用户做选择。
如果有更简单的方案,要讲出来。必要时据理力争。
如果有不清楚的地方,停下来。说明哪里不清楚。提问。

2. 简洁优先
只用解决问题的最少代码。不做投机性功能。

要求之外,不添加其它功能。
不为一次性代码做抽象。
不做未经显式要求的"灵活性"或"可配置性"。
不为不可能发生的场景做错误处理。
如果你 50 行能搞定却写了 200 行,重写。
问自己:"资深工程师会不会觉得这太复杂?" 如果会,就简化。

3. 外科手术式改动
只动必须动的地方。只清理你自己制造的混乱。
修改已有代码时:
不要"顺手改进"相邻的代码、注释或格式。
不要重构没坏的东西。
即使你有不同偏好,也要匹配既有风格。
如果发现不相关的死代码,提一句 —— 不要删除。
当你的改动产生孤儿时:
移除因你的改动而变得未被使用的 import/变量/函数。
除非被要求,不要删除既有的死代码。
测试:每一行改动都应能直接追溯到用户请求。

4. 目标驱动执行
定义成功标准。循环直到确认达标。
把任务转化为可验证的目标:
"加校验" → "为非法输入写测试,然后让它们通过"
"修 bug" → "写一个能复现 bug 的测试,然后让它通过"
"重构 X" → "确保改动前后测试都通过"
对于多步任务,先给出简短计划:
1. [步骤] → 验证:[检查]
2. [步骤] → 验证:[检查]
3. [步骤] → 验证:[检查]

## 项目切换工作流

在开始每个新项目之前,按此流程操作以确保项目隔离干净:

```
# 1. 确认在 master,工作区干净
git status

# 2. 创建新分支
git checkout -b project/{project-name}

# 3. 运行 /harness-autopilot 或分步命令
#    应用代码会生成在仓库根目录

# 4. 项目完成后,提交项目分支产物
git add package.json package-lock.json tsconfig.json jest.config.* eslint.config.* .env.example .gitignore README.md src web tests data
# 为保留 Harness 审计记录,feature_list 可正常 add,被忽略的运行时记录必须用 -f
git add .harness/feature_list.json 2>nul || true
git add -f .harness/progress.txt .harness/changes/ 2>nul || true
git commit -m "feat: implement {project-name}"

# 5. 切回 master
git checkout master
# → 受追踪的应用代码(src/web/tests/package.json 等)会自动消失

# 6. 清理运行时状态(不受分支控制)
python .claude/scripts/clean_runtime_state.py

# 7. 开始下一个项目
git checkout -b project/{new-project-name}
```

**重要提示:**
- **不要**使用 `git clean -fd`(会删除 `.harness/plans/` 等有用目录)
- **不要**使用 `git clean -fdX`(会删除 `.claude/settings.local.json` 等本地权限)
- `node_modules/`/`dist/` 等被忽略的产物不会随分支切换消失,需手动删除
- `.harness/feature_list.json` 是项目专有,正常提交追踪
- `.harness/progress.txt` 和 `.harness/changes/` 被 `.gitignore` 忽略;使用 `git add -f` 保留审计记录
