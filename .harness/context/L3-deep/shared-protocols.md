# Shared Protocols (L3-deep)

> Shared formats, commands, and process definitions for all Agents. Agent definitions use `→ see shared-protocols` to reference this file.

---

## 1. Quality Gate Commands

Read from `quality_gates` section in `.harness/config/harness.json`, not hardcoded. Standard order:

| # | Gate | required/optional | Command Key |
|---|------|-------------------|-------------|
| 1 | Build | required | `build_command` |
| 2 | TypeCheck | required | `typecheck_command` |
| 3 | Lint | optional | `lint_command` |
| 4 | Tests | required | `test_command` (includes `min_coverage` check) |
| 5 | Security | optional | `security_scan_command` |
| 6 | Diff | optional | `diff_command` |
| 7 | Smoke Test | optional | `smoke_test_command` |
| 8 | Consistency | required | `consistency_check_command` |

required gate missing command → **FAIL** (project configuration incomplete).
optional gate missing command → **SKIP** (record reason, don't block).

## 2. Failure-Log Format

File: `.harness/failure-log.jsonl` (append-only JSONL)

```json
{"ts":"2026-05-22T10:00:00Z","stage":"code|review|verify|autopilot|owner","feature":"F001","gate":"build","severity":"FAIL","detail":"Specific reason","suggestion":"Fix suggestion"}
```

All Agents read last N entries in step 1 (memory feed) (default 5, adjustable via `failure-log-manager.py --tail N`).
Skip if file doesn't exist, don't error.

## 3. Git Commit Format

```
<type>(<scope>): <description>

Harness-Feature-ID: F{ID}
```

Types: feat, fix, refactor, test, chore, perf, ci, docs.

Optional trailers (for important decisions):
- `Constraint:` Active constraint
- `Rejected:` Rejected alternative and reason
- `Directive:` Warning to future modifiers
- `Confidence:` high | medium | low
- `Scope-risk:` narrow | moderate | broad

## 4. Progress.txt Format

Append-only text, add per session:

```
=== Session {YYYY-MM-DD} #{number} ({Agent name}) ===
Target: F{ID} - {feature name}
- What worked: {effective methods}
- What didn't: {failures}
- Files changed: {file list}
- Tests: {N/M passed}, coverage {X%}
- Next: {next step suggestion}
```

## 5. Change Directory Naming

`.harness/changes/{type}-{feature_id}-{YYYYMMDD}/`

- `type`: analysis / coding / review / verification
- `feature_id`: lowercase kebab-case (F001 → f001)
- Subdirectories within: analysis/ coding/ review/ verification/

## 6. Review Report Format

Start with `# Review Report`, end with `**Recommendation**: APPROVED / NEEDS_CHANGES`.

Finding format:
```
### [CRITICAL|HIGH|MEDIUM|LOW] {issue description}
- **File**: src/path.ts:line number
- **Problem**: Specific description
- **Fix**: Fix suggestion
- **Reason**: Why this is a problem
```

## 7. Verification Report Format

8-phase table + failure details + confidence (HIGH/MEDIUM/LOW).

## 8. Gatekeeper Evaluation Format

Start with `# Entry Evaluation — G{1-5}: {name}`, include decision (PASS/FAIL/REWORK), confidence, verification rounds, evaluation basis.

## 9. Consistency Check 7 Issue Types

| # | Type | Severity |
|---|------|----------|
| 1 | IMPORT_PATH_INVALID | HIGH |
| 2 | MODEL_FIELD_MISMATCH | CRITICAL |
| 3 | CONSTRUCTOR_ARG_MISMATCH | CRITICAL |
| 4 | TYPE_IMPORT_PATH_INVALID | HIGH |
| 5 | PROPS_TYPE_MISMATCH | MEDIUM |
| 6 | MISSING_DEPENDENCY | MEDIUM |
| 7 | ROUTE_PARAM_TYPE_MISMATCH | HIGH |

## 10. Context Window Discipline

- Fill rate < 40% (quality red line, not cost limit)
- Sub-agent returns summary, don't keep full code in main context
- Features with >5 files use explore sub-agent for isolation
- Phase boundaries can consider compression (discard previous phase temporary exploration results)
