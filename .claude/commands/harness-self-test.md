---
description: Harness 框架自检 —— 对框架完整性进行 6 阶段机械化验证
---

# /harness-self-test

机械化验证 Harness 框架完整性。不依赖任何目标项目代码,仅检查 harness 本身。

## 快速执行(推荐)

运行可执行自检脚本:

```bash
python .claude/scripts/harness-self-test.py
```

支持的参数:
- `--json`:输出机器可读的 JSON
- `--phase N`:仅运行指定阶段

脚本实现了完整的 6 阶段检查。若脚本不可用(如新环境),按下方手动步骤执行。

## 手动执行步骤

按顺序执行以下 6 个阶段,每个阶段输出 PASS 或 FAIL:

### 阶段 1:文件完整性

检查所有必需文件是否存在:

**Agents(7 个)**:
- `.claude/agents/harness-owner.md`
- `.claude/agents/harness-initializer.md`
- `.claude/agents/harness-coder.md`
- `.claude/agents/harness-reviewer.md`
- `.claude/agents/harness-verifier.md`
- `.claude/agents/harness-gatekeeper.md`
- `.claude/agents/harness-autopilot.md`

**命令(10 个)**:
- `.claude/commands/harness-init.md`
- `.claude/commands/harness-analyze.md`
- `.claude/commands/harness-code.md`
- `.claude/commands/harness-review.md`
- `.claude/commands/harness-verify.md`
- `.claude/commands/harness-status.md`
- `.claude/commands/harness-save.md`
- `.claude/commands/harness-resume.md`
- `.claude/commands/harness-autopilot.md`
- `.claude/commands/harness-self-test.md`

**技能(6 个)**:
- `.claude/skills/harness-coding/SKILL.md`
- `.claude/skills/harness-context/SKILL.md`
- `.claude/skills/harness-debugging/SKILL.md`
- `.claude/skills/harness-review/SKILL.md`
- `.claude/skills/harness-session/SKILL.md`
- `.claude/skills/harness-verification/SKILL.md`

**规则(5 个)**:
- `.claude/rules/pipeline-gates.md`
- `.claude/rules/coding-invariants.md`
- `.claude/rules/context-budget.md`
- `.claude/rules/error-handling.md`
- `.claude/rules/security-hardening.md`

**钩子(10 个)**:
- `.claude/hooks/on-stop.py`
- `.claude/hooks/on-file-change.py`
- `.claude/hooks/validate-feature-write.py`
- `.claude/hooks/create-change-dir.py`
- `.claude/hooks/generate-summary.py`
- `.claude/hooks/append-changelog.py`
- `.claude/hooks/diff-stat.py`
- `.claude/hooks/security-scan.py`
- `.claude/hooks/smoke-test.py`
- `.claude/hooks/consistency-check.py`

**脚本(6 个)**:
- `.claude/scripts/harness-self-test.py`
- `.claude/scripts/benchmark-runner.py`
- `.claude/scripts/trajectory.py`
- `.claude/scripts/run_command.py`
- `.claude/scripts/coverage_check.py`
- `.claude/scripts/clean_runtime_state.py`

**配置 + 上下文 + Wiki**:
- `.harness/config/harness.json`
- `.harness/context/L1-core.md`
- `.harness/context/L2-analyze.md`
- `.harness/context/L2-coding.md`
- `.harness/context/L2-review.md`
- `.harness/context/L3-deep/api-reference.md`
- `.harness/context/L3-deep/testing-patterns.md`
- `.harness/wiki/architecture.md`
- `.harness/wiki/conventions.md`
- `.harness/wiki/data-model.md`
- `.harness/wiki/system-topology.md`
- `.harness/benchmarks/todo-benchmark.json`
- `.harness/benchmarks/knowledge-discovery.json`

PASS 条件:所有文件存在。

### 阶段 2:配置可解析

- `.harness/config/harness.json` 可由 `python -c "import json; json.load(open('.harness/config/harness.json'))"` 解析
- JSON 包含必需字段:`version`、`project`、`quality_gates`、`pipeline`、`context`、`agents`、`autopilot`
- `quality_gates` 包含:`security_scan_command`、`consistency_check_command`
- `language_profiles` 存在,且每个 profile 包含:`build_command`、`test_command`、`min_coverage`
- `pipeline` 包含:`required_gates`
- `autopilot` 包含:`max_coder_retries`、`max_verify_retries`、`max_consecutive_fails`

PASS 条件:JSON 可解析且必需字段完整。

### 阶段 3:钩子可执行

- 所有 10 个 `.py` 钩子文件可由 `python -c "import py_compile; py_compile.compile('path')"` 编译
- `security-scan.py` 运行 `python .claude/hooks/security-scan.py` 返回退出码 0
- `consistency-check.py` 运行 `python .claude/hooks/consistency-check.py` 不报导入错误

PASS 条件:所有钩子可编译,security-scan 退出码为 0,consistency-check 可启动。

### 阶段 4:交叉引用一致性

- `harness.json` 中 `context.L1_file` 指向的文件存在
- `harness.json` 中 `context.L2_files` 的所有文件存在
- 对于 `harness.json` 中 `quality_gates` 里以 `python .claude/hooks/` 开头的 `*_command` 字段,脚本文件存在:
  - `security_scan_command`
  - `diff_command`
  - `smoke_test_command`
  - `consistency_check_command`
  - 非 Python 脚本命令(如 `npm audit`、`npm run build`)仅检查非空,不检查文件存在
- `harness.json` 中的 `pipeline` 不应包含指向不存在脚本的命令(如已移除的 `repomap_command`)
- `.claude/settings.json` 中钩子注册引用的所有脚本存在
- `data-model.md` 中的 autopilot 字段定义与 `harness.json` 一致

PASS 条件:所有交叉引用均指向存在的文件/字段。

### 阶段 5:Agent 一致性

- `harness-reviewer.md` 的 `disallowedTools` 包含 `Edit` 和 `Write`
- `harness-gatekeeper.md` 的 `disallowedTools` 包含 `Edit` 和 `Write`
- `harness-coder.md` 在引用 failure-log 时具备"文件不存在则跳过"的容错处理
- `harness-verifier.md` 明确声明不执行重试
- `harness-verifier.md` 阶段数为 8(与验证技能、verify 命令一致)
- `harness-verifier.md` 区分必需/可选门禁及 SKIP 规则
- `harness-autopilot.md` 从 harness.json 读取重试配置(非硬编码)
- `harness-autopilot.md` 从 harness.json 读取质量门禁(非硬编码命令)

PASS 条件:所有 Agent 约束与配置一致。

### 阶段 6:运行时状态干净

- `.harness/.session-changes.txt` 为空或不存在
- `.harness/.dirty-marker.json` 的 `status` 字段不为 `"dirty"`(或文件不存在)
- `.harness/progress.txt` 不含目标项目的陈旧记录
- `.harness/changes/` 目录存在

PASS 条件:运行时状态干净。

## 输出格式

```
Harness 自检报告
━━━━━━━━━━━━━━━━━━━━━━━
阶段 1 文件完整性:    ✅ PASS (55/55) / ❌ FAIL (缺失: ...)
阶段 2 配置可解析:     ✅ PASS / ❌ FAIL (原因)
阶段 3 钩子可执行:     ✅ PASS (10/10) / ❌ FAIL (编译错误于 ...)
阶段 4 交叉引用:       ✅ PASS / ❌ FAIL (断链引用: ...)
阶段 5 Agent 一致性:   ✅ PASS / ❌ FAIL (问题: ...)
阶段 6 运行时状态:     ✅ PASS / ❌ FAIL (陈旧: ...)
━━━━━━━━━━━━━━━━━━━━━━━
总体:✅ 全部 PASS / ❌ N 个失败
```
