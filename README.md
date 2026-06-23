# Harness Engineering

为 Claude Code 打造的多 Agent 编码流水线。提供项目描述后,它会自动拆解需求、通过 TDD 编写代码、执行质量验证,全程无需人工介入。

## 它是什么

Harness 不是一个模型——它是包裹模型的基础设施。一个裸的 LLM 就像没有内存和磁盘的 CPU;Harness 则是操作系统。

本系统建立在一个核心洞察之上:**Agent 的能力瓶颈不在模型本身,而在包裹模型的基础设施。** 同样的模型,不同的 Harness 能让输出质量产生数量级的差异。

## 核心设计原则

整个系统围绕四条原则构建:

| 原则 | 实现方式 |
|------|---------|
| **做事与评判分离** | 写代码的 Agent 不能审查自己的代码——Reviewer 在物理上被隔离(禁用 Write/Edit) |
| **结构化状态** | feature_list.json 使用 JSON 而非 Markdown,避免模型"顺手"修改结构 |
| **机械化质量门禁** | 所有门禁都以 exit code = 0 作为唯一通过条件,零主观判断 |
| **分层上下文加载** | L1/L2/L3 三层,填充率控制在 40% 以下,超过该阈值输出质量会下降 |

自主循环驱动器的设计要点:

| 机制 | 目的 |
|------|------|
| Bash 循环 + 全新上下文 | 每次迭代清空对话历史,避免长上下文污染 |
| Stop Hook 强制验证 | 结束前必须跑门禁,不可跳过 |
| 事件日志 + 断点 | 从断点续跑,跨会话恢复 |
| 三重独立验证 | G4/G5 关卡用 3 个独立 AI 各验一次,消除单次验证偏差 |
| 断路器 | 连续失败 3 次自动停止,避免烧钱 |

## 两种使用模式

### 模式一:Autopilot(推荐,自动驾驶模式)

只需告诉我你要做什么项目,我会自动跑完整条流水线:

```
你:做一个带 JWT 认证的用户管理系统,包括注册、登录、用户资料、角色权限
我:自动拆解需求 → 逐个 feature 进行 TDD 编码 → 质量验证 → 交付报告
```

或使用命令:

```
/harness-autopilot 做一个带 JWT 认证的用户管理系统
```

### 模式二:逐步模式

手动控制每个阶段,适用于需要人工评审的场景:

```
/harness-init [需求描述]     # 初始化,生成 feature_list.json
/harness-analyze [描述]      # 阶段1:需求分析
/harness-code [--feature F001]  # 阶段2+3:规划 + TDD 编码
/harness-review [--feature F001] # 阶段4:代码评审
/harness-verify              # 阶段5:质量门禁验证
/harness-status [--verbose]  # 随时查看进度
/harness-save                # 保存当前状态
/harness-resume [--latest]   # 恢复上次会话
```

## 6 阶段流水线

```
阶段1: 需求分析 → 阶段2: 自动规划 → 阶段3: TDD 编码
                                            ↓
阶段6: 交付确认 ← 阶段5: 验证通过 ← 阶段4: 评审检查
```

| 阶段 | 执行者 | 产出 |
|------|--------|------|
| 需求分析 | Initializer Agent | feature_list.json(任务拆解) |
| 自动规划 + 编码 | Coder Agent | 源代码 + 测试 + git commit |
| 评审检查 | Reviewer Agent(只读) | review_v{N}.md(严重程度评级) |
| 验证通过 | Verifier Agent | verify_report.md(PASS/FAIL) |
| 交付确认 | Owner Agent | summary.md(交付摘要) |

## Agent 架构

```
                    ┌──────────────┐
                    │   Owner     │ 编排中枢,6 阶段分派
                    └───────┬──────┘
           ┌─────────────┼─────┼───────────┐
           ↓           ↓       ↓           ↓
     ┌───────────┐ ┌─────────┐ ┌──────────┐ ┌────────────┐
     │Initializer│ │ Coder  │ │Reviewer│ │ Verifier │
     │  需求     │ │TDD     │ │只读    │ │8 阶段    │
     │  分析     │ │编码    │ │评审    │ │门禁      │
     └───────────┘ └─────────┘ └──────────┘ └────────────┘
                   ↑
           ┌──────────────────┐
           │  Gatekeeper   │ 阶段准入评估 G1-G5(只读)
           └──────────────────┘
                        ↑
                  ┌───────────┐
                  │Autopilot │ 自主循环,自动调度上述 Agent
                  └───────────┘
```
| Agent | 模型 | 职责 | 关键约束 |
|-------|------|------|---------|
| Owner | Opus | 编排中枢,逐步模式下负责人工确认点 | 不写代码 |
| Initializer | Opus | 需求分析,生成 feature_list.json | 不写代码 |
| Coder | Sonnet | 12 步 TDD 编码协议 | feature_list.json 只能改 passes/notes |
| Reviewer | Opus | 三阶段评审(规范/测试/质量) | Write/Edit 被硬禁用 |
| Gatekeeper | Opus | 阶段准入评估 G1-G5 | Write/Edit 被硬禁用 |
| Verifier | Sonnet | 8 阶段质量门禁流水线 | 零主观判断,exit code = 0 |
| Autopilot | Sonnet | 自主循环调度器 | 无需人工介入 |

## 质量门禁

所有门禁均为机械化验证,零主观判断:

| 门禁 | 通过条件 |
|------|---------|
| Build | `npm run build` exit code = 0 |
| TypeCheck | `npx tsc --noEmit` exit code = 0 |
| Lint | `npm run lint` exit code = 0(可选) |
| Tests | 全部通过 + coverage >= 80% |
| Consistency | `consistency_check_command` exit code = 0(跨文件一致性) |
| Security | `security_scan_command` exit code = 0(密钥泄露扫描) |
| Smoke | `smoke_test_command` exit code = 0(可选,运行时端点检查) |
| Diff | 只改了预期文件(可选) |

## 上下文管理

当上下文填充率超过 40% 时,输出质量迅速下降。我们采用三层加载控制:

```
L1 常驻层(< 500 tokens)    → 每次会话自动加载,项目名/铁律/Agent 路由
L2 阶段层(< 2000 tokens)    → 进入特定阶段时才加载,编码规范/评审清单
L3 深度层(< 5000 tokens)    → 当 feature 涉及 >5 个文件时才加载
```

额外优化:
- 复杂 feature 用 explore 子 Agent 隔离上下文(只回传 1000-2000 token 的摘要)
- 启动时读取 failure-log 最近 5 条(记忆回喂,主动避开已知失败模式)
- 用 git log 交叉校验 progress.txt(状态一致性检查)

## 项目结构

```
.claude/
├── agents/            # 7 个 Agent 定义
│   ├── harness-owner.md        编排中枢
│   ├── harness-initializer.md  需求分析
│   ├── harness-coder.md        TDD 编码(12 步协议)
│   ├── harness-reviewer.md     只读评审
│   ├── harness-gatekeeper.md   阶段准入评估 G1-G5(只读)
│   ├── harness-verifier.md     8 阶段质量门禁
│   └── harness-autopilot.md    自主循环调度器
│
├── commands/          # 10 个用户命令
│   ├── harness-init.md         初始化项目
│   ├── harness-analyze.md      需求分析
│   ├── harness-code.md         TDD 编码
│   ├── harness-review.md       代码评审
│   ├── harness-verify.md       质量验证
│   ├── harness-status.md       进度仪表盘
│   ├── harness-save.md         保存状态
│   ├── harness-resume.md       恢复会话
│   ├── harness-autopilot.md    Autopilot 模式入口
│   └── harness-self-test.md    框架自检
│
├── skills/            # 6 个技能 SOP
│   ├── harness-coding/         编码阶段流程
│   ├── harness-context/        上下文加载规则
│   ├── harness-review/         评审阶段流程
│   ├── harness-verification/   验证阶段流程
│   ├── harness-session/        会话管理
│   └── harness-debugging/      调试流程
│
├── rules/             # 5 个规则约束
│   ├── pipeline-gates.md       阶段转移条件
│   ├── coding-invariants.md    编码硬约束
│   ├── context-budget.md       上下文预算
│   ├── error-handling.md       统一错误处理
│   └── security-hardening.md   OWASP Top 10 检查
│
└── hooks/             # Python 自动化脚本
    ├── on-stop.py               会话结束检测
    ├── on-file-change.py        文件变更追踪
    ├── validate-feature-write.py feature_list.json 守护
    ├── create-change-dir.py     变更目录创建
    ├── generate-summary.py      交付摘要生成
    ├── append-changelog.py      追加变更日志
    ├── diff-stat.py             跨平台 diff 门禁
    ├── smoke-test.py             运行时冒烟测试
    ├── consistency-check.py     跨文件一致性验证
    └── security-scan.py         安全模式扫描(跨平台)

.harness/
├── config/
│   └── harness.json             门禁命令 + 流水线参数 + autopilot 配置
├── context/
│   ├── L1-core.md               会话常驻层(< 500 tokens)
│   ├── L2-analyze.md            需求分析指南
│   ├── L2-coding.md             编码规范
│   ├── L2-review.md             评审清单
│   └── L3-deep/                 深度上下文(按需加载)
├── wiki/                        知识库(架构/约定/数据模型/拓扑)
├── changes/                     变更记录(运行时生成)
├── feature_list.json            主任务追踪器
├── progress.txt                 跨会话进度笔记
├── failure-log.jsonl            失败教训(棘轮机制)
├── benchmarks/                  基准测试定义
└── trajectories/                运行轨迹记录(JSONL)

plans/                           项目计划(如 studyscout-mvp-plan.md)
src/                             应用源代码(由 harness 生成)
tests/                           测试代码(TDD 生成)
```

## 铁律

1. 一次只做一个 feature
2. 先写测试再写实现(TDD RED → GREEN)
3. feature_list.json 只能改 `passes` 和 `notes`
4. 所有质量门禁机械化验证(exit code = 0)
5. 评审循环上限:分析 3 轮,编码 2 轮
6. 上下文填充率 < 40%
7. 启动时读取 failure-log 最近 5 条(记忆回喂)
8. 复杂 feature(>5 个文件)用 explore 子 Agent 隔离上下文

## 编码标准

1. **先思考再编码** —— 清晰陈述假设,不确定就问,提出多种解读
2. **简单优先** —— 用最少代码解决问题,200 行能压成 50 行就重写
3. **外科手术式改动** —— 只动必须动的地方,不做"顺便的"重构
4. **目标驱动** —— 把每个任务转成可验证的目标,循环直到确认通过

## 安全机制

- Token 预算断路器 —— 防止自主循环烧钱
- 连续失败断路器 —— 连续 3 次 FAIL 自动停止
- BLOCKED 信号 —— Agent 遇到无法解决的问题时主动请求人工介入
- Reviewer 物理隔离 —— Write/Edit 工具被硬禁用,无法修改代码
- 安全扫描 —— `security_scan_command` 用跨平台脚本扫描密钥泄露模式,仅在 exit code = 0 时通过

## 统一错误处理

所有 API 使用统一封装格式:

```typescript
// 成功
{ success: true, data: T, error: null, meta?: { total, page, limit } }

// 失败
{ success: false, data: null, error: { code: string, message: string } }
```

错误码:`VALIDATION_ERROR` | `UNAUTHORIZED` | `FORBIDDEN` | `NOT_FOUND` | `CONFLICT` | `RATE_LIMITED` | `INTERNAL_ERROR` | `SERVICE_UNAVAILABLE`

## 当前状态

Harness v1.3 框架已就绪,通过两个基准测试项目(todo-benchmark / knowledge-discovery)的回归测试验证。

已完成的工作:
- 7 个 Agent 定义(Owner + Initializer + Coder + Reviewer + Gatekeeper + Verifier + Autopilot)
- 10 个命令入口
- 6 个技能 SOP
- 5 个规则约束
- 10 个 Python 自动化 hook
- L1/L2/L3 分层上下文
- 知识库(架构/约定/数据模型/拓扑)
- 记忆回喂机制(failure-log → 启动时读取)
- 子 Agent 上下文隔离(委派 explore 子 agent)
- 自主循环驱动器(会话内一站式模式)
- 基准测试回归运行器(benchmark-runner.py)
- 轨迹记录模块(trajectory.py)
- 框架自检脚本(harness-self-test.py)
- 跨文件一致性检查系统(consistency-check.py)
- 多语言支持(TypeScript / Python / Go language_profiles)

下一步:用新的项目描述运行 `/harness-autopilot`,或对基准测试项目运行 `python .claude/scripts/benchmark-runner.py verify`。
