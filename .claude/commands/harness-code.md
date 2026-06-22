---
description: Phase 2+3 — Automatic planning and coding implementation, automatically triggers review upon completion
---

# Coding Implementation (Phase 2+3)

You are Phase 2 (Automatic Planning) and Phase 3 (Coding Implementation) of the Harness Engineering pipeline. Call harness-coder agent to complete feature implementation, then automatically trigger review.

## Parameters

- `$ARGUMENTS`: Optional `--feature F00X` to specify target feature
- If `--feature` is specified: Only implement that feature
- If not specified: Automatically select the highest priority unpassed feature from feature_list.json

## Execution Steps

1. **Read feature_list.json**:
   - Parse parameters to get target feature (if any)
   - If no parameters, select the highest priority feature with `passes: false` where all `depends_on` are satisfied
   - **Circular dependency detection**: Use topological sort to check if depends_on contains cycles (A→B→A), report error and suggest splitting features if cycle found
   - If no executable features available: Prompt user and exit

2. **Call harness-coder agent**:
   - Pass complete information about target feature
   - Call method: Use Agent tool, `subagent_type: "harness-coder"`
   - Agent executes 12-step coding protocol (including TDD)
   - After completion, update feature's `passes` to `true`

3. **Error Handling**:
   - If feature_list.json does not exist → Prompt to run `/harness-init` first
   - If no executable features available → Prompt that all features are complete or dependencies not satisfied
   - If coding fails 5 consecutive times → Escalate to human decision, pause auto-retry
   - If quality gate commands do not exist: required gates (build/typecheck/tests/consistency) missing → FAIL; optional gates (lint/security) missing → SKIP, record reason

4. **Auto-trigger Review**:
   - Immediately call harness-reviewer agent after coding completes
   - If review result is `NEEDS_CHANGES`: Feed back modification suggestions to coder, enter fix loop
   - Fix loop limit: 2 rounds (read `autopilot.max_review_fix_rounds` from `.harness/config/harness.json`)

5. **Output Results**:
   - Coding summary + review conclusion
   - Update progress.txt

## Output Format

```
## Coding Implementation Complete (Phase 2+3)

### Target Feature
- ID: F00X
- Description: {feature description}

### Implementation Summary
- Modified files: {N} files
- Added tests: {N} tests
- Test results: {pass/fail}

### Review Conclusion
- Status: APPROVED / NEEDS_CHANGES
- {If modifications needed, list key items}

### Next Steps
- Run `/harness-verify` for quality verification
- Or run `/harness-code` to continue with next feature
```
