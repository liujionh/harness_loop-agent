---
description: Phase 5 — Quality verification, run 8-phase quality gate pipeline
---

# Quality Verification (Phase 5)

You are Phase 5 of the Harness Engineering pipeline. Call harness-verifier agent to run the complete 8-phase quality gate pipeline and produce PASS/FAIL conclusion.

## Parameters

- `$ARGUMENTS`: No parameters

## Execution Steps

1. **Read Configuration**:
   - Read quality gate configuration from `.harness/config/harness.json`
   - Confirm build, type check, lint, test commands
   - Read `pipeline.required_gates` to confirm required gate list (if `required_gates` does not exist, default to `["build", "typecheck", "tests", "consistency"]`)

2. **Call harness-verifier agent**:
   - Call method: Use Agent tool, `subagent_type: "harness-verifier"`
   - Agent executes 8-phase verification pipeline:
     1. Build verification (`build_command`)
     2. Type check (`typecheck_command`)
     3. Code standards (`lint_command`)
     4. Test suite (`test_command` + `min_coverage`)
     5. Security pattern scan (`security_patterns`)
     6. Diff review (`diff_command`)
     7. Runtime smoke test (`smoke_test_command`)
     8. Cross-file consistency check (`consistency_check_command`)
   - Each phase runs independently, record pass/fail
   - required gate missing command → FAIL; optional gate missing command → SKIP

3. **Error Handling**:
   - If harness.json does not exist → Prompt to run `/harness-init` first
   - required gate command not configured → Mark as FAIL (project configuration incomplete)
   - optional gate command not configured → Mark as SKIP, record reason
   - If verification fails 5 consecutive times → Escalate to human decision

4. **Output Verification Report**:
   - Summarize results of each phase
   - If any failures, list specific error messages
   - Update progress.txt

## Output Format

```
## Quality Verification Report (Phase 5)

### Verification Conclusion: PASS / FAIL

### Phase Results
| Phase | Check Item | Required/Optional | Result | Details |
|-------|------------|-------------------|--------|---------|
| 1 | Build | required | PASS/FAIL | {duration} |
| 2 | Type Check | required | PASS/FAIL | {error count} |
| 3 | Code Standards | optional | PASS/FAIL/SKIP | {warning count} |
| 4 | Test Suite | required | PASS/FAIL | {passed}/{total}, coverage {actual}% |
| 5 | Security Scan | optional | PASS/FAIL/SKIP | {secrets/dependency vulns/env vars} |
| 6 | Diff Review | optional | PASS/FAIL | {changed file count} |
| 7 | Smoke Test | optional | PASS/FAIL/SKIP | {endpoint pass count/total} |
| 8 | Consistency Check | required | PASS/FAIL/SKIP | {0 issues or N issues} |

### Next Steps
- PASS → All quality gates passed, can continue to next feature
- FAIL → Fix according to failure items and re-run `/harness-verify`
```
