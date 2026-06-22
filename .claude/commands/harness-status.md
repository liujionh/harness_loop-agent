---
description: Progress dashboard — View feature completion status and project progress
---

# Progress Dashboard

Display current progress status of Harness Engineering project.

## Parameters

- `$ARGUMENTS`: Optional `--verbose` to display detailed session history

## Execution Steps

1. **Read feature_list.json**:
   - If file does not exist: Prompt user to run `/harness-init` first to initialize project
   - Parse features array, calculate status statistics

2. **Read progress.txt**:
   - Parse historical session records (if any)
   - Extract recent activity summaries

3. **Calculate Statistics**:
   - Total feature count
   - Passed count (`passes: true`)
   - Remaining count (`passes: false`)
   - Pass rate
   - Next feature to process

4. **If `--verbose`**:
   - Display recent 5 session summaries from progress.txt
   - Display detailed notes for each feature

5. **Output ASCII Dashboard**

## Output Format

```
╔══════════════════════════════════════════╗
║     Harness Engineering Progress Dashboard ║
╠══════════════════════════════════════════╣
║ Project: {project_name}                  ║
║ Total Features: {total}                  ║
║ Passed:   {passed} ✓                     ║
║ Remaining: {remaining}                   ║
║ Pass Rate: {rate}%                       ║
╠══════════════════════════════════════════╣
║ Next:     F00X — {feature description}    ║
╚══════════════════════════════════════════╝

### Feature Status
| ID | Feature | Priority | Status | Test Steps |
|----|---------|----------|--------|------------|
| F001 | {name} | P1 | ✓ PASS | {N} steps |
| F002 | {name} | P2 | ○ TODO | {N} steps |

### [--verbose mode: Recent session summaries]
1. {date} — {summary}
2. {date} — {summary}
```
