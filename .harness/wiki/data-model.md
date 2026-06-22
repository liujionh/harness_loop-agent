# Data Model

> Core data structure definitions for the Harness system.

## feature_list.json

Main task tracker, created by Initializer, Coder only modifies `passes` and `notes` fields.

```typescript
interface FeatureList {
  version: number;
  project: string;
  created_at: string;       // ISO 8601
  last_updated: string;     // ISO 8601
  features: Feature[];
}

interface Feature {
  id: string;               // Format: F001, F002, ...
  feature: string;          // Feature description
  test_steps: string[];     // 2-5 mechanically verifiable steps
  passes: boolean;          // Passed or not
  priority: number;         // 1 = highest
  depends_on: string[];     // List of dependent feature IDs
  notes: string;            // Notes
  category: string;         // Category: functional, security, performance, ...
}
```

### Iron Rules

Coder Agent can only modify the following fields of Feature:
- `passes` — boolean, set to true when all quality gates pass
- `notes` — string, record notes during implementation

Other fields can only be created and modified by Initializer.

## harness.json

Project configuration file.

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

Cross-session progress notes, append-only plain text.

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

Append-only audit log, one JSON record per line.

```typescript
interface ChangeLogEntry {
  ts: string;           // ISO 8601 timestamp
  change: string;       // Change name
  feature: string;      // Feature ID
  stage: string;        // Current stage
  action: string;       // Action
  files: string[];      // Involved files
  tests?: string;       // Test results
  coverage?: string;    // Coverage
  review?: string;      // Review conclusion
  commit?: string;      // Git commit hash
}
```

## failure-log.jsonl

Agent failure records, core data source for ratchet mechanism. All gate fails, verify fails, unexpected skips must be written.

```typescript
interface FailureLogEntry {
  ts: string;               // ISO 8601 timestamp
  stage: string;            // Occurrence stage (code/review/verify/autopilot)
  agent: string;            // Erring Agent name (harness-coder / harness-verifier / harness-autopilot)
  feature: string;          // Associated Feature ID (e.g., F001)
  gate: string;             // Failed gate name (build/typecheck/lint/test/security/smoke/consistency)
  severity: string;         // FAIL | SKIP (SKIP only for optional gate missing command)
  detail: string;           // Failure description (human readable, includes specific error info)
  suggestion: string;       // Fix suggestion (for next agent to read and avoid)
  // Following are optional backward compatibility fields
  error_type?: string;      // Error classification (build_failed / test_failed / consistency_violation etc.)
  fix_applied?: boolean;    // Whether automatically fixed
  rule_added_or_updated?: string;  // Rule added or modified due to this
}
```

## Change Directory Structure

One change directory per requirement, naming rule: `{type}-{feature_id}-{YYYYMMDD}`.
- `{type}`: coding / review / verify
- `{feature_id}`: lowercase kebab-case of Feature ID (e.g., F001 → f001)
- `{YYYYMMDD}`: Date

```
.harness/changes/{type}-{feature_id}-{YYYYMMDD}/
├── summary.md           # Full process trace summary
├── analysis/
│   ├── spec.md          # Requirements specification
│   └── tasks.md         # Task breakdown
├── coding/
│   └── coding_report.md # Coding report
├── review/
│   ├── review_v1.md     # Review report (version increments, don't delete old versions)
│   └── review_v2.md
└── verification/
    └── verify_report.md # Verification report
```
