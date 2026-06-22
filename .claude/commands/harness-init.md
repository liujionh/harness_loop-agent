---
description: Initialize new project — Generate feature_list.json and project skeleton from requirements description
---

# Project Initialization

You are the entry point to the Harness Engineering pipeline. Based on user requirements description, call harness-initializer agent to complete project initialization.

## Parameters

- `$ARGUMENTS`: Requirements description text, or app_spec.txt file path
- If no parameter provided: Check if `app_spec.txt` exists in project root, use it as input if present
- If neither available: Prompt user to provide requirements description

## Execution Steps

1. **Determine Input Source**:
   - If `$ARGUMENTS` is a file path and file exists → Read file content as requirements
   - If `$ARGUMENTS` is text → Use directly as requirements description
   - If no parameters → Check project root directory `app_spec.txt`
   - If none available → Prompt user: `Please provide requirements description or app_spec.txt file path`

2. **Call harness-initializer agent**:
   - Pass requirements description to agent
   - Agent will complete: requirements analysis → feature breakdown → feature_list.json generation → project skeleton creation → spec.md/tasks.md writing
   - **Call method**: Use Agent tool, `subagent_type: "harness-initializer"`

3. **Error Handling**:
   - If `app_spec.txt` does not exist and user did not provide description → Prompt user for input
   - If feature_list.json already exists → Ask user whether to overwrite (requires confirmation)
   - If agent outputs invalid JSON → Require agent to regenerate
   - If project skeleton creation fails (e.g., npm init fails) → Log error, ask user whether to continue

4. **Output Summary**:
   - Read generated `.harness/feature_list.json`
   - Display feature count and list overview
   - Display created project structure
   - Inform user of next steps

## Output Format

```
## Project Initialization Complete ✓

### Input
- Requirements source: {file path or "user input"}
- Feature count: {N} features

### Feature List
| ID | Feature | Priority | Dependencies | Test Steps |
|----|---------|----------|---------------|------------|
| F001 | {name} | P1 | - | {N} steps |

### Project Structure
{list created key files and directories}

### Next Steps
Run `/harness-code` to start implementing the first feature
```
