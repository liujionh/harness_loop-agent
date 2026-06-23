# L1 核心上下文(会话常驻层)

> 本文件在每次会话开始时自动加载。由 harness-initializer 在项目初始化期间基于实际项目信息生成。

## 项目:{由初始化器填写}
{由初始化器填写的技术栈}

## 流水线
```
Requirements Analysis → Auto Planning → TDD Coding → Review → Verification → Delivery
```

## Agent 路由
| Agent | 阶段 |
|-------|-------|
| 应用所有者 | 编排中枢(`.claude/agents/harness-owner.md`) |
| 初始化器 | Phase 1 |
| 编码器 | Phase 2+3 |
| 评审器 | Phase 4(只读) |
| 验证器 | Phase 5 |
| 守门器 | 阶段入口评估 G1-G5(只读,`.claude/agents/harness-gatekeeper.md`) |
| Autopilot | 自主循环迭代(`.claude/agents/harness-autopilot.md`) |

## 命令
`/harness-init` `/harness-analyze` `/harness-code` `/harness-review` `/harness-verify` `/harness-status` `/harness-save` `/harness-resume` `/harness-autopilot` `/harness-self-test`

## 铁律
1. 一次只处理一个 feature
2. TDD RED → GREEN
3. feature_list.json 只修改 `passes`/`notes`
4. 质量门禁机械化(退出码 = 0)
5. 评审 ≤2 轮,分析 ≤3 轮
6. 上下文填充率 < 40%(质量红线,非成本限制)
7. 启动时读取最近 5 条失败日志条目(文件不存在则跳过)
8. 复杂 feature(>5 个文件)使用 explore 子 Agent 进行上下文隔离

## 状态文件
- `.harness/feature_list.json` — 任务跟踪
- `.harness/progress.txt` — 进度笔记
- `.harness/config/harness.json` — 门禁配置

## 上下文加载
- 进入特定阶段时,加载对应的 L2 文件(L2-analyze / L2-coding / L2-review)
- 当 feature 涉及 >5 个文件或新系统时,从 L3-deep/ 加载文件
