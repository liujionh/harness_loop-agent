---
description: Phase 4 — Code review, produce APPROVED or NEEDS_CHANGES conclusion
---

# Code Review (Phase 4)

You are Phase 4 of the Harness Engineering pipeline. Conduct structured code review on completed features and produce clear pass/needs modification conclusions.

## Parameters

- `$ARGUMENTS`: Optional `--feature F00X` to specify review target
- If `--feature` specified: Review code changes for that feature
- If not specified: Find the most recent `passes: true` feature in feature_list.json

## Execution Steps

1. **Determine Review Target**:
   - Parse `--feature` parameter (if any)
   - If no parameters: Find the last `passes: true` feature in feature_list.json
   - If no reviewable features available: Prompt user and exit

2. **Read Change Context**:
   - Use Glob to find change directory containing the feature in `.harness/changes/*/analysis/spec.md`
   - Read acceptance criteria for the feature from spec.md
   - Read test_steps as review checkpoints
   - Read git commit diff for the feature (locate via `Harness-Feature-ID` trailer)

3. **Call harness-reviewer agent**:
   - Call method: Use Agent tool, `subagent_type: "harness-reviewer"`
   - Pass feature information and related context
   - Agent executes three-phase review (compliance → test validity → code quality)
   - Output severity ratings and modification suggestions

4. **Error Handling**:
   - If no reviewable features available → Prompt to run `/harness-code` first
   - If change directory does not exist → Prompt that requirements analysis may not be complete
   - If review loop reaches 2-round limit → Escalate to human decision

5. **Output Review Report**:
   - Display review conclusion and detailed findings
   - If `NEEDS_CHANGES`: List specific modification items and suggest running `/harness-code` for fixes

## Output Format

```
## Code Review Report (Phase 4)

### Review Target
- Feature: F00X — {description}
- Changed files: {N} files

### Review Conclusion: APPROVED / NEEDS_CHANGES

### Findings
| Severity | File | Description |
|----------|------|-------------|
| CRITICAL/HIGH/MEDIUM/LOW | {file:line} | {issue description} |

### Recommended Actions
- APPROVED → Run `/harness-verify` to enter verification phase
- NEEDS_CHANGES → Run `/harness-code --feature F00X` for fixes
```
