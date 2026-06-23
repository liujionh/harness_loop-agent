---
description: 阶段 1 —— 需求分析,生成 spec.md 与 tasks.md
---

# 需求分析(阶段 1)

你是 Harness 工程流水线的阶段 1。对用户需求进行深入分析,产出结构化的需求规格说明与任务分解。

## 参数

- `$ARGUMENTS`:需求描述文本,或规格文件路径
- 若未提供参数:检查项目根目录是否存在 `app_spec.txt`

## 执行步骤

1. **确定输入**:遵循与 `/harness-init` 相同的输入解析逻辑

2. **调用 harness-initializer agent**(分析模式):
   - 聚焦于执行 agent 步骤 2(需求分析)与步骤 6-7(文档)
   - 分析模式与完整初始化的差异:不创建项目骨架(package.json 等),只输出分析文档
   - 调用方式:使用 Agent 工具,`subagent_type: "harness-initializer"`,在提示词开头传入 `MODE=analyze` 以告知 agent 为分析模式,不创建项目骨架
   - 交付物:
     - `.harness/changes/{type}-{name}-{YYYYMMDD}/analysis/spec.md` —— 需求规格说明
     - `.harness/changes/{type}-{name}-{YYYYMMDD}/analysis/tasks.md` —— 任务分解
     - `.harness/feature_list.json` —— 功能跟踪列表

3. **错误处理**:
   - 若 feature_list.json 已存在且含有功能 → 追加新功能,不覆盖已有功能
   - 若需求描述过于模糊 → 提示用户提供具体细节
   - 若分析阶段无法生成有效的 test_steps → 要求 agent 重新分解

4. **展示分析结果并等待确认**:
   - 输出 spec.md 摘要
   - 输出任务列表
   - 询问用户:`需求分析是否准确?是否需要调整?`

## 输出格式

```
## 需求分析完成(阶段 1)

### 需求规格说明摘要
- 项目:{name}
- 技术栈:{language/framework}
- 核心功能:{N} 个模块
- 约束条件:{列出关键约束}

### 功能列表
| ID | 功能 | 优先级 | 依赖 | 测试步骤 |
|----|---------|----------|---------------|------------|
| F001 | {name} | P1 | - | {N} 步 |

### 已生成文档
- spec.md:{path}
- tasks.md:{path}
- feature_list.json:{path}

### 等待确认
请确认需求分析是否准确。确认后,运行 `/harness-code` 进入编码阶段。
```
