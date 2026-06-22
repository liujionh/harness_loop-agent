---
description: Resume last session — Read session file, display status summary, continue unfinished work
---

# Resume Session

Restore context from a previously saved session file, enabling users to seamlessly continue unfinished work.

## Parameters

- `$ARGUMENTS`: Optional `--latest` to automatically select the most recent session file
- If `--latest` specified: Load the most recent session directly
- If not specified: List all available sessions for user selection

## Execution Steps

1. **Find Session Files**:
   - Scan all `*-session.md` files in `.harness/sessions/` directory
   - Sort by modification time (newest first)

2. **Select Session**:
   - If `--latest`: Automatically select the newest session file
   - If no parameters: List the most recent 5 sessions for user selection
   - If no session files available: Prompt user that there are no saved sessions

3. **Display Session Summary** (structured briefing):
   - Extract key information from session file
   - Present to user: What was done last, current status, blockers, exact next steps

4. **Ask User**:
   - `Continue from where you left off? (y/n)`
   - If `y`: Based on "Exact Next Steps" in session file, determine corresponding phase and auto-execute corresponding command
   - If `n`: Only display status, let user decide next steps

5. **If Continuing**:
   - Determine command to execute from "Exact Next Steps" content in session file:
     - If next step is coding → `/harness-code --feature F00X`
     - If next step is review → `/harness-review --feature F00X`
     - If next step is verification → `/harness-verify`
     - If next step is analysis → `/harness-analyze`
   - Default fallback: `/harness-code --feature F00X`

## Output Format

```
## Session Resume

### Recent Session
> {date} — {session filename}

### Last Work Content
- Completed items: {What WORKED summary}
- Issues encountered: {What Did NOT Work summary}

### Current Status
- Feature progress: {passed}/{total}
- File changes: {Current State summary}
- Blockers: {Blockers or "none"}

### Exact Next Steps
- {Exact Next Step content}

### Continue from where you left off? (y/n)
> Enter y to auto-execute `/harness-code --feature F00X`
> Enter n to return to manual control
```
