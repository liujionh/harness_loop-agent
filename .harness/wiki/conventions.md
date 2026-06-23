# 团队约定与隐性知识

> 记录 Agent 需要知道但无法从代码直接推导的知识。

## 项目约定

### 文件命名
- Agent 定义:`harness-{role}.md`
- 命令定义:`harness-{command}.md`
- 技能定义:`harness-{skill}/SKILL.md`
- 规则定义:`{domain}.md`(如 `pipeline-gates.md`)
- 上下文文件:`L1-core.md`、`L2-{stage}.md`、`L3-deep/{topic}.md`

### 目录约定
- `.claude/` — Claude Code 原生扩展(agents、commands、skills、rules)
- `.harness/` — 运行时状态(config、context、wiki、changes、sessions)
- `src/` — 目标项目源代码
- `tests/` — 目标项目测试

### 状态文件约定
- `feature_list.json` — 初始化器只创建结构,编码器只修改 passes/notes
- `progress.txt` — 只追加,不要删除旧内容(但会归档到 sessions/)
- `change-log.jsonl` — 只追加的 JSON Lines,每行一条记录

### Git 约定
- 提交格式:`<type>(<scope>): <description>`
- 必须包含 Trailer:`Harness-Feature-ID: F001`
- 可选 Trailer:`Constraint:`、`Rejected:`、`Directive:`、`Confidence:`、`Scope-risk:`、`Not-tested:`
- 注意:Git 提交 trailer 不等同于 change-log.jsonl 的 ChangeLogEntry,二者相互独立
- 每个 feature 一个独立提交

### 技术栈约定
- 运行时:Node.js
- 语言:TypeScript(strict 模式)
- 框架:Express
- 校验:Zod
- 测试:Jest + Supertest
- 包管理:npm

## 隐性知识

### 为什么 feature_list.json 用 JSON 而非 Markdown?
模型不会随意修改 JSON 文件的字段结构,但会随意修改 Markdown 文件的格式和内容。JSON 格式天然约束模型行为。

### 为什么评审 Agent 是只读的?
做的 Agent 和判的 Agent 必须分离。共享上下文会导致评审者"迁就"实现者的结果,让写代码的 AI 评审自己的代码,几乎总会放过自己的问题。

### 为什么门禁必须是退出码?
任何无法被程序自动检查的规则,Agent 都会逐渐偏离。自然语言门禁条件(如"检查 CI 是否通过")对 Agent 而言是模糊的;只有像退出码 = 0 这样机械化的条件才能真正约束行为。

### 为什么控制上下文填充率在 40% 以下?
超过 40%,输出质量会迅速下降——幻觉增多、循环输出、格式错误。这是 LLM 的固有局限。

### 为什么有评审循环次数限制?
无限制的评审循环会导致 Agent 无限自校正("修复→评审→再修复"),浪费大量 token 和时间。设置上限,超出则升级给人工,更高效。

### 为什么"无聊的技术更好"?
优先使用标准库和经过广泛验证的包。新技术有趣但风险更高、文档更少,Agent 更容易出错。
