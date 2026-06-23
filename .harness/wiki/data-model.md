# 数据模型

> Harness 系统的核心数据结构定义。

## feature_list.json

主任务跟踪器,由初始化器创建,编码器只修改 `passes` 和 `notes` 字段。

```typescript
interface FeatureList {
  version: number;
  project: string;
  created_at: string;       // ISO 8601
  last_updated: string;     // ISO 8601
  features: Feature[];
}

interface Feature {
  id: string;               // 格式:F001、F002、...
  feature: string;          // Feature 描述
  test_steps: string[];     // 2-5 个可机械化验证的步骤
  passes: boolean;          // 是否通过
  priority: number;         // 1 = 最高
  depends_on: string[];     // 依赖的 feature ID 列表
  notes: string;            // 备注
  category: string;         // 类别:functional、security、performance、...
}
```

### 铁律

编码器 Agent 只能修改 Feature 的以下字段:
- `passes` — 布尔值,所有质量门禁通过时设为 true
- `notes` — 字符串,记录实现过程中的备注

其他字段只能由初始化器创建和修改。

## harness.json

项目配置文件。

```typescript
interface HarnessConfig {
  version: number;
  project: {
    name: string;
    language: string;
    framework: string;
    package_manager: string;
    frontend: string;
  };
  language_profiles: Record<string, {
    build_command: string;
    typecheck_command: string;
    lint_command: string;
    test_command: string;
    security_scan_command: string;
    min_coverage: number;
    skeleton: { files: string[]; dev_dependencies: string[]; scripts: Record<string, string> };
    coverage_exclude_patterns: string[];
  }>;
  quality_gates: {
    build_command: string;
    typecheck_command: string;
    lint_command: string;
    test_command: string;
    min_coverage: number;
    security_patterns: string[];
    security_scan_command: string;
    dependency_audit_command: string;
    dependency_audit_fallback: string;
    diff_command: string;
    smoke_test_command: string;
    consistency_check_command: string;
    coverage_exclude_patterns: string[];
  };
  pipeline: {
    max_iterations_per_feature: number;
    max_review_fix_rounds: number;
    max_analysis_rounds: number;
    max_type_fix_rounds: number;
    auto_review: boolean;
    auto_verify: boolean;
    compact_at_phase_boundary: boolean;
    skip_gatekeeper: boolean;
    verification_rounds: number;
    triple_verification_gates: string[];
    consistency_fix_rounds: number;
    consistency_severity_block: string[];
    required_gates: string[];
    optional_gates_on_stop: string[];
  };
  context: {
    L1_file: string;
    L2_files: Record<string, string>;
    L3_dir: string;
    shared_dependencies: string;
  };
  agents: {
    initializer_model: string;
    coder_model: string;
    reviewer_model: string;
    verifier_model: string;
    gatekeeper_model: string;
  };
  autopilot: {
    max_coder_retries: number;
    max_review_fix_rounds: number;
    max_verify_retries: number;
    max_consecutive_fails: number;
    max_features: number;
    max_features_per_batch: number;
    model: string;
    mode: string;
    auto_branch: boolean;
    auto_commit: boolean;
  };
  dependency_fallbacks: Record<string, {
    alternative: string;
    reason: string;
    detect: string;
  }>;
  environment: {
    node_version_check: boolean;
    registry_check: boolean;
    native_build_check: boolean;
  };
}
```

## progress.txt

跨会话进度笔记,只追加纯文本。

```
=== Session {date} #{id} ({Agent}) ===
Target: {goal}
- What worked: {what was effective}
- What didn't: {what failed}
- Files changed: {changed files}
- Tests: {test results}
- Next: {next step}
```

## change-log.jsonl

只追加审计日志,每行一条 JSON 记录。

```typescript
interface ChangeLogEntry {
  ts: string;           // ISO 8601 时间戳
  change: string;       // 变更名称
  feature: string;      // Feature ID
  stage: string;        // 当前阶段
  action: string;       // 动作
  files: string[];      // 涉及文件
  tests?: string;       // 测试结果
  coverage?: string;    // 覆盖率
  review?: string;      // 评审结论
  commit?: string;      // Git 提交哈希
}
```

## failure-log.jsonl

Agent 失败记录,棘轮机制的核心数据源。所有门禁失败、验证失败、意外跳过都必须写入。

```typescript
interface FailureLogEntry {
  ts: string;               // ISO 8601 时间戳
  stage: string;            // 发生阶段(code/review/verify/autopilot)
  agent: string;            // 出错 Agent 名称(harness-coder / harness-verifier / harness-autopilot)
  feature: string;          // 关联的 Feature ID(如 F001)
  gate: string;             // 失败的门禁名(build/typecheck/lint/test/security/smoke/consistency)
  severity: string;         // FAIL | SKIP(SKIP 仅用于 optional 门禁缺少命令)
  detail: string;           // 失败描述(人类可读,包含具体错误信息)
  suggestion: string;       // 修复建议(供下一个 Agent 读取并规避)
  // 以下为可选的向后兼容字段
  error_type?: string;      // 错误分类(build_failed / test_failed / consistency_violation 等)
  fix_applied?: boolean;    // 是否已自动修复
  rule_added_or_updated?: string;  // 因此问题而新增或修改的规则
}
```

## 变更目录结构

每个需求一个变更目录,命名规则:`{type}-{feature_id}-{YYYYMMDD}`。
- `{type}`:coding / review / verify
- `{feature_id}`:Feature ID 的小写 kebab-case(如 F001 → f001)
- `{YYYYMMDD}`:日期

```
.harness/changes/{type}-{feature_id}-{YYYYMMDD}/
├── summary.md           # 全流程追踪摘要
├── analysis/
│   ├── spec.md          # 需求规格说明
│   └── tasks.md         # 任务分解
├── coding/
│   └── coding_report.md # 编码报告
├── review/
│   ├── review_v1.md     # 评审报告(版本递增,不要删除旧版本)
│   └── review_v2.md
└── verification/
    └── verify_report.md # 验证报告
```
