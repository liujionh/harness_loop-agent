---
name: harness-verification
description: Harness verification skill — 8-phase quality gate pipeline execution protocol
origin: harness
---

# Verification Skill

## Applicable Scenarios
- Verify functionality meets test_steps after coding completion
- Execute complete quality gate pipeline after review approval
- Any time code quality needs confirmation

## 8-Phase Verification Pipeline

### Phase 1: Build Verification (required)
```bash
# Read build_command from .harness/config/harness.json
npm run build
# Pass condition: exit code = 0
```

### Phase 2: Type Check (required)
```bash
# Read typecheck_command from harness.json
npx tsc --noEmit
# Pass condition: exit code = 0
```

### Phase 3: Code Standards (optional)
```bash
# Read lint_command from harness.json
npm run lint
# Pass condition: exit code = 0
# Can SKIP if command doesn't exist
```

### Phase 4: Test Suite (required)
```bash
# Read test_command from harness.json
npm test -- --coverage
# Pass condition: All pass + coverage ≥ min_coverage (default 80%)
```

### Phase 5: Security Scan (optional)
```bash
# Phase 5a: Sensitive information pattern scan
python .claude/hooks/security-scan.py
# Pass condition: exit code = 0

# Phase 5b: Dependency security audit
npm audit --audit-level=high
# Pass condition: exit code = 0

# Phase 5c: Environment variable leak check
# Search for hardcoded process.env references in src/
```

### Phase 6: Diff Review (optional)
```bash
python .claude/hooks/diff-stat.py
# Pass condition: Only expected files changed
```

### Phase 7: Runtime Smoke Test (optional)
```bash
python .claude/hooks/smoke-test.py
# Start dev server → call health/register/login/CRUD → verify 401
# Can SKIP for pure frontend projects
```

### Phase 8: Cross-File Consistency Check (required)
```bash
python .claude/hooks/consistency-check.py
# Check 7 types of cross-file issues: import paths/model field names/constructor arguments/type imports/Props/dependency declarations/route parameters
# Pass condition: Zero CRITICAL/HIGH issues
```

## SKIP Rules

- **required gates** (Phase 1/2/4/8) missing command → **FAIL** (project configuration incomplete)
- **optional gates** (Phase 3/5/6/7) missing command → **SKIP** (record reason)
- Distinction rules read from `pipeline.required_gates`, default `[build, typecheck, tests, consistency]`

## Output Format

```markdown
# Verification Report

**Date**: {YYYY-MM-DD} | **Feature**: F{ID}

## Overall Result: PASS | FAIL

## Phase Results
| Phase | Required/Optional | Status | Details |
|-------|-------------------|--------|---------|
| Build | required | ✅/❌ | ... |
| Type Check | required | ✅/❌ | ... |
| Code Standards | optional | ✅/❌/⏭ | ... |
| Test Suite | required | ✅/❌ | ... |
| Security Scan | optional | ✅/❌/⏭ | ... |
| Diff Review | optional | ✅/❌ | ... |
| Smoke Test | optional | ✅/❌/⏭ | ... |
| Consistency Check | required | ✅/❌ | ... |

## Confidence: HIGH | MEDIUM | LOW
```

## Key Principles

1. **Mechanized judgment**: All gates judged by exit code or script output, zero subjective judgment
2. **Short-circuit failure**: Any phase failure immediately stops subsequent phases, return to coding for fix
3. **Don't modify code**: Verifier only reports, doesn't fix
4. **Commands configurable**: All commands read from harness.json, not hardcoded
5. **required vs optional**: required missing=FAIL, optional missing=SKIP
6. **failure-log forced write**: Any FAIL or unexpected SKIP must append to `.harness/failure-log.jsonl`

## Gate Failure Handling

| Failed Phase | Handling Method |
|--------------|-----------------|
| Build | Return to coding phase to fix compile errors |
| TypeCheck | Return to coding phase to fix type errors |
| Lint | Return to coding phase to fix code style |
| Tests | Return to coding phase to fix tests or supplement tests |
| Security | Return to coding phase to remove sensitive information |
| Diff | Check if unexpected files were changed |
| Smoke | Return to coding phase to fix runtime issues |
| Consistency | Return to coding phase to fix cross-file inconsistencies |
