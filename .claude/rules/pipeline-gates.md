# 流水线门禁规则

## 阶段流转条件

> **注意**:阶段 2(自动规划)与阶段 3(编码实现)已合并,由 harness-coder Agent 统一处理,不存在独立的"阶段 2 完成"状态。

### 进入编码的条件(阶段 2+3)
- feature_list.json 存在且有效
- 目标功能的 passes = false
- 目标功能 depends_on 中的所有功能 passes = true
- 需求分析已确认:功能存在于 feature_list.json 中(由 `/harness-init` 或 `/harness-analyze` 生成)

### 进入评审的条件(阶段 4)
- 编码阶段完成(目标功能在 feature_list.json 中 passes = true,且存在该功能的 git commit)
- 所有本地质量门禁通过(build/typecheck/lint/test/security)
- 功能在 feature_list.json 中标记为 passes = true

### 进入验证的条件(阶段 5)
- 评审结论为 APPROVED(零 CRITICAL 发现)
- 评审报告写入 review_v{N}.md

### 进入交付的条件(阶段 6)
- 验证报告总体结果为 PASS
- 全部 8 个验证阶段通过(含 v1.2 新增的一致性检查)

## 回滚规则

| 触发条件 | 回滚至 | 最大尝试次数 |
|-------------------|-------------|--------------|
| 需求分析失败 | 阶段 1 重新分析 | 3 轮 |
| 评审发现 CRITICAL | 阶段 3 编码修复 | 2 轮 |
| 验证报告 FAIL | 阶段 3 编码修复 | 5 次 |
| **一致性检查发现 CRITICAL/HIGH** | **阶段 3 编码修复** | **3 轮** |
| 用户拒绝交付 | 阶段 1 重新分析 | 不限 |

## 人工介入确认节点

### 手动模式(harness-owner 分派)

以下 5 个节点会暂停等待用户确认:
1. 阶段 1 之后:需求分析结果确认
2. 阶段 3 之后:编码完成确认
3. 阶段 4 之后:评审结果确认
4. 阶段 5 之后:验证结果确认
5. 阶段 6:最终交付确认

### Autopilot 模式(harness-autopilot 分派)

- 全自动执行,不暂停等待用户确认
- 功能摘要与交付报告直接输出,由用户自行查看
- 仅在达到 `max_consecutive_fails` 限制时停止并向用户报告

## 机械化质量门禁条件

所有门禁都必须可程序化验证。以下为标准通过条件:

| 门禁 | 必需/可选 | 通过条件(须全部满足) |
|------|-------------------|----------------------------------|
| Build | **必需** | exit code = 0 |
| TypeCheck | **必需** | exit code = 0 |
| Tests | **必需** | 所有测试通过 AND 覆盖率 ≥ 80% |
| Consistency | **必需** | consistency_check_command exit code = 0(零 CRITICAL/HIGH 问题) |
| Lint | 可选 | exit code = 0(命令不存在则 SKIP) |
| Security | 可选 | security_scan_command exit code = 0(命令不存在则 SKIP) |
| Smoke Test | 可选 | smoke_test_command exit code = 0(纯前端项目 SKIP) |
| Diff | 可选 | 仅预期文件被改动 |

### SKIP 规则

- **必需门禁缺少命令 → FAIL**:项目配置不完整,不可跳过
- **可选门禁缺少命令 → SKIP**:记录原因,不阻断
- 在自动模式(autopilot)下,G4/G5 评估遇到必需 SKIP 应视为 **FAIL**
- 任何门禁命令执行失败(exit code != 0)→ **FAIL**(无论必需还是可选)

自然语言形式的门禁条件无效。例如:
- ❌ "检查 CI 是否通过"
- ✅ "status == SUCCESS && total_tests > 0 && passed == total"
