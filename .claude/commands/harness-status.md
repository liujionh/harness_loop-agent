---
description: 进度面板 —— 查看功能完成状态和项目进度
---

# 进度面板

展示 Harness 工程项目的当前进度状态。

## 参数

- `$ARGUMENTS`:可选的 `--verbose` 用于展示详细的会话历史

## 执行步骤

1. **读取 feature_list.json**:
   - 若文件不存在:提示用户先运行 `/harness-init` 初始化项目
   - 解析 features 数组,计算状态统计

2. **读取 progress.txt**:
   - 解析历史会话记录(若有)
   - 提取近期活动摘要

3. **计算统计数据**:
   - 总功能数
   - 已通过数(`passes: true`)
   - 剩余数(`passes: false`)
   - 通过率
   - 下一个待处理功能

4. **若指定 `--verbose`**:
   - 展示 progress.txt 中最近 5 个会话摘要
   - 展示每个功能的详细备注

5. **输出 ASCII 面板**

## 输出格式

```
╔══════════════════════════════════════════╗
║     Harness Engineering Progress Dashboard ║
╠══════════════════════════════════════════╣
║ Project: {project_name}                  ║
║ Total Features: {total}                  ║
║ Passed:   {passed} ✓                     ║
║ Remaining: {remaining}                   ║
║ Pass Rate: {rate}%                       ║
╠══════════════════════════════════════════╣
║ Next:     F00X — {feature description}    ║
╚══════════════════════════════════════════╝

### 功能状态
| ID | 功能 | 优先级 | 状态 | 测试步骤 |
|----|---------|----------|--------|------------|
| F001 | {name} | P1 | ✓ PASS | {N} 步 |
| F002 | {name} | P2 | ○ TODO | {N} 步 |

### [--verbose 模式:近期会话摘要]
1. {日期} — {摘要}
2. {日期} — {摘要}
```
