---
description: 初始化新项目 —— 根据需求描述生成 feature_list.json 和项目骨架
---

# 项目初始化

你是 Harness 工程流水线的入口。基于用户需求描述,调用 harness-initializer agent 完成项目初始化。

## 参数

- `$ARGUMENTS`:需求描述文本,或 app_spec.txt 文件路径
- 若未提供参数:检查项目根目录是否存在 `app_spec.txt`,若存在则作为输入
- 若两者都不可用:提示用户提供需求描述

## 执行步骤

1. **确定输入来源**:
   - 若 `$ARGUMENTS` 是文件路径且文件存在 → 读取文件内容作为需求
   - 若 `$ARGUMENTS` 是文本 → 直接作为需求描述
   - 若无参数 → 检查项目根目录的 `app_spec.txt`
   - 若都不可用 → 提示用户:`请提供需求描述或 app_spec.txt 文件路径`

2. **调用 harness-initializer agent**:
   - 将需求描述传递给 agent
   - agent 将完成:需求分析 → 功能分解 → feature_list.json 生成 → 项目骨架创建 → spec.md/tasks.md 编写
   - **调用方式**:使用 Agent 工具,`subagent_type: "harness-initializer"`

3. **错误处理**:
   - 若 `app_spec.txt` 不存在且用户未提供描述 → 提示用户输入
   - 若 feature_list.json 已存在 → 询问用户是否覆盖(需要确认)
   - 若 agent 输出无效 JSON → 要求 agent 重新生成
   - 若项目骨架创建失败(如 npm init 失败) → 记录错误,询问用户是否继续

4. **输出摘要**:
   - 读取生成的 `.harness/feature_list.json`
   - 展示功能数量和列表概览
   - 展示创建的项目结构
   - 告知用户后续步骤

## 输出格式

```
## 项目初始化完成 ✓

### 输入
- 需求来源:{文件路径或"用户输入"}
- 功能数量:{N} 个功能

### 功能列表
| ID | 功能 | 优先级 | 依赖 | 测试步骤 |
|----|---------|----------|---------------|------------|
| F001 | {name} | P1 | - | {N} 步 |

### 项目结构
{列出创建的关键文件和目录}

### 后续步骤
运行 `/harness-code` 开始实现第一个功能
```
