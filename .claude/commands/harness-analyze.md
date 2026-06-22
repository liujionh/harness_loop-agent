---
description: Phase 1 — Requirements analysis, generate spec.md and tasks.md
---

# Requirements Analysis (Phase 1)

You are Phase 1 of the Harness Engineering pipeline. Conduct deep analysis of user requirements and produce structured requirement specifications and task breakdowns.

## Parameters

- `$ARGUMENTS`: Requirements description text, or spec file path
- If no parameter provided: Check for `app_spec.txt` in project root directory

## Execution Steps

1. **Determine Input**: Follow same input parsing logic as `/harness-init`

2. **Call harness-initializer agent** (analysis mode):
   - Focus on executing agent steps 2 (requirements analysis) and 6-7 (documentation)
   - Difference between analysis mode and full initialization: No project skeleton creation (package.json, etc.), only output analysis documents
   - Call method: Use Agent tool, `subagent_type: "harness-initializer"`, pass `MODE=analyze` at prompt start to inform agent of analysis mode, no project skeleton creation
   - Deliverables:
     - `.harness/changes/{type}-{name}-{YYYYMMDD}/analysis/spec.md` — Requirements specification
     - `.harness/changes/{type}-{name}-{YYYYMMDD}/analysis/tasks.md` — Task breakdown
     - `.harness/feature_list.json` — Feature tracking list

3. **Error Handling**:
   - If feature_list.json already exists and has features → Append new features, do not overwrite existing ones
   - If requirements description is too vague → Prompt user to provide specific details
   - If analysis stage cannot generate valid test_steps → Require agent to redo breakdown

4. **Display Analysis Results and Await Confirmation**:
   - Output spec.md summary
   - Output task list
   - Ask user: `Are the requirements analysis accurate? Do you need adjustments?`

## Output Format

```
## Requirements Analysis Complete (Phase 1)

### Requirements Specification Summary
- Project: {name}
- Tech Stack: {language/framework}
- Core Features: {N} modules
- Constraints: {list key constraints}

### Feature List
| ID | Feature | Priority | Dependencies | Test Steps |
|----|---------|----------|---------------|------------|
| F001 | {name} | P1 | - | {N} steps |

### Documents Generated
- spec.md: {path}
- tasks.md: {path}
- feature_list.json: {path}

### Awaiting Confirmation
Please confirm whether the requirements analysis is accurate. After confirmation, run `/harness-code` to enter the coding phase.
```
