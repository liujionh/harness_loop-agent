# 系统拓扑

> 模块依赖与数据流,供 Agent 快速理解系统结构。

## 整体架构

```
┌─────────────────────────────────────────────────────┐
│                    Claude Code                       │
│                                                     │
│  User Input → Command → Agent → Skill → Hook → FS  │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## 6 阶段流水线数据流

```
用户需求
   │
   ▼
[/harness-init] ──→ harness-initializer
   │                     │
   │                     ├─→ .harness/feature_list.json
   │                     ├─→ .harness/changes/{name}/analysis/spec.md
   │                     ├─→ .harness/changes/{name}/analysis/tasks.md
   │                     └─→ 项目骨架(package.json、tsconfig.json、src/、tests/)
   │
   ▼
[/harness-analyze] ──→ harness-initializer(分析模式)
   │                     │
   │                     ├─→ 更新 feature_list.json
   │                     └─→ 更新 analysis/
   │
   ▼
[/harness-code] ──→ harness-coder
   │                     │
   │                     ├─→ L2-coding.md 上下文
   │                     ├─→ src/ 源文件
   │                     ├─→ tests/ 测试文件
   │                     ├─→ .harness/changes/{name}/coding/coding_report.md
   │                     ├─→ git 提交(带 Harness-Feature-ID trailer)
   │                     └─→ Hook 自动跟踪变更文件
   │
   ▼ 自动触发
[/harness-review] ──→ harness-reviewer(只读)
   │                     │
   │                     ├─→ L2-review.md 上下文
   │                     ├─→ 读取 spec.md + test_steps + git diff
   │                     └─→ .harness/changes/{name}/review/review_v1.md
   │
   ▼ APPROVED
[/harness-verify] ──→ harness-verifier
   │                     │
   │                     ├─→ 读取 harness.json 配置
   │                     ├─→ 运行 build → typecheck → lint → test → security → diff
   │                     └─→ .harness/changes/{name}/verification/verify_report.md
   │
   ▼ PASS
[/harness-status] ──→ harness-owner
                         │
                         ├─→ .harness/changes/{name}/summary.md(generate-summary.py)
                         ├─→ .harness/changes/change-log.jsonl(append-changelog.py)
                         └─→ 用户确认 → 完成
```

## 文件依赖

### Agent 读取的文件

| Agent | 必读 | 可选文件 |
|-------|-----------|----------------|
| 初始化器 | $ARGUMENTS / app_spec.txt | harness.json |
| 编码器 | feature_list.json、progress.txt、目标 feature 源代码 | L3-deep/*(按需)、wiki/*(按需) |
| 评审器 | spec.md、tasks.md、test_steps、git diff | L2-review.md |
| 验证器 | harness.json(门禁配置) | 无 |

### Agent 写入的文件

| Agent | 写入文件 | 限制 |
|-------|-------------|--------------|
| 初始化器 | feature_list.json、spec.md、tasks.md、L1-core.md、项目骨架 | 创建时写入 |
| 编码器 | src/*、tests/*、passes/notes 字段、progress.txt、coding_report.md | 只修改 passes/notes |
| 评审器 | review_v{N}.md | 代码只读,只写报告 |
| 验证器 | verify_report.md | 只写报告 |
| 应用所有者 | summary.md、change-log.jsonl | 交付阶段写入 |

## Hook 触发链

```
Write/Edit 工具调用
   │
   ├─→ [PreToolUse] validate-feature-write.py
   │      └─→ 检查是否在写入/编辑 feature_list.json,违规则阻断(exit 1)
   │
   ├─→ [执行 Write/Edit]
   │
   └─→ [PostToolUse] on-file-change.py
          └─→ 追加到 .harness/.session-changes.txt

会话结束
   │
   └─→ [Stop] on-stop.py
          ├─→ 检测 git dirty → 写入 .dirty-marker.json
          └─→ 提示运行 /harness-save
```

## 目录职责图

```
.claude/                          ← Claude Code 扩展(版本控制)
├── agents/    6 个 Agent 定义     ← WHO(谁来做)
├── commands/  10 个用户命令       ← WHEN(何时触发)
├── skills/    6 个技能 SOP        ← HOW(怎么做)
├── rules/     5 个规则约束        ← CONSTRAINT(不能做什么)
├── hooks/     8 个自动化脚本      ← AUTO(自动做什么)
└── settings.json                 ← 配置(权限 + hook 注册)

.harness/                         ← 运行时状态(无版本控制)
├── config/    harness.json       ← 门禁配置
├── context/   L1/L2/L3          ← 分层上下文
├── wiki/      4 个知识文档       ← 知识库
├── changes/   变更目录 + 日志     ← 变更管理
└── sessions/  会话文件           ← 跨会话恢复
```

## 关键路径

| 场景 | 涉及文件路径 |
|----------|---------------------|
| 新需求启动 | command → initializer → feature_list.json → changes/{name}/analysis/ |
| 编码实现 | coder → src/*、tests/* → feature_list.json(passes) → git 提交 |
| 代码评审 | reviewer → review_v{N}.md(不动源码) |
| 质量验证 | verifier → harness.json(门禁命令)→ bash 退出码 |
| 会话恢复 | progress.txt + sessions/ + .dirty-marker.json |
