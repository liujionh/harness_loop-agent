# 项目架构概览

> Harness 工程系统的架构文档,供 Agent 理解项目整体结构。

## 系统目标

为 Claude Code 构建一个多 Agent 编码流水线系统,通过 6 阶段流水线(分析→规划→编码→评审→验证→交付)约束 AI 编码 Agent 行为,以提升代码质量和开发效率。

## 核心设计原则

整个系统围绕四条原则构建:

| 原则 | 实现 |
|-----------|----------------|
| 做判分离 | 四要素架构(Rules/Skills/Wiki/Changes)+ 应用所有者 Agent 编排 + 评审器物理只读 |
| 结构化状态 | 三文件模型(feature_list.json + progress.txt + git)+ Agent 角色分离 |
| 机械化质量门禁 | 所有门禁以退出码 = 0 作为唯一判定,零主观判断 |
| 上下文窗口管理 | L1/L2/L3 分层加载,填充率控制在 40% 以下 |

## 核心架构

### 四要素支撑

```
Rules(规则系统)     — 告诉 Agent "标准是什么"
  ├── pipeline-gates.md    流水线门禁
  ├── coding-invariants.md 编码硬约束
  ├── context-budget.md    上下文预算
  ├── error-handling.md    统一错误处理
  └── security-hardening.md 安全加固

Skills(技能系统)    — 告诉 Agent "怎么做"
  ├── harness-session/     会话管理 SOP
  ├── harness-coding/      编码 SOP(含 12 步协议 + 变更驱动测试)
  ├── harness-review/      评审 SOP
  ├── harness-verification/ 验证 SOP
  ├── harness-context/     上下文加载 SOP
  └── harness-debugging/   调试 SOP

Wiki(知识库)        — 告诉 Agent "系统长什么样"
  ├── architecture.md      本文件
  ├── data-model.md        数据模型
  ├── conventions.md       团队约定
  └── system-topology.md   系统拓扑

Changes(变更管理)— 记录 Agent "做了什么"
  ├── change-log.jsonl     审计日志
  ├── {type}-{name}-{YYYYMMDD}/  每个需求一个变更目录
  └── sessions/            会话历史文件
```

### Agent 角色

```
harness-owner(编排中枢)
  ├── 分派 harness-initializer(需求分析)
  ├── 分派 harness-coder(编码实现)
  ├── 分派 harness-reviewer(代码评审,只读)
  ├── 分派 harness-verifier(质量验证)
  └── 分派 harness-gatekeeper(阶段入口评估 G1-G5,只读)

harness-autopilot(自主模式,串行调用以上全部 Agent + 守门器 G1-G5)
```

### 6 阶段流水线

```
Phase 1: 需求分析     →  Phase 2: 自动规划     →  Phase 3: 编码实现(TDD)
(初始化器)              (编码器内置)              (编码器,12 步协议)
                                                                      ↓
Phase 6: 交付确认  ←   Phase 5: 验证通过  ← Phase 4: 评审检查
(应用所有者)              (验证器)                  (评审器,只读)
```

每个阶段边界都有守门器入口评估(G1-G5)。

### 状态管理

三文件模型:
- `feature_list.json` — JSON 格式任务跟踪器(模型不会随意修改结构)
- `progress.txt` — 纯文本进度笔记(只追加)
- Git 历史 — 持久化变更记录

## 技术决策

| 决策 | 选择 | 原因 |
|----------|--------|--------|
| 配置格式 | JSON | 模型不会随意修改 JSON 结构 |
| 进度格式 | 纯文本 | 灵活追加,Agent 可自然读写 |
| 评审独立性 | 只读 Agent | 做判分离,防止自审放过问题 |
| 门禁判定方式 | 退出码 | 不可机械化 = 无效约束,会逐渐偏离 |
| 上下文加载 | 分层 L1/L2/L3 | 控制填充率在 40% 以下 |
