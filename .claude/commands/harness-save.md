---
description: Save current session state — Write session file, update progress log
---

# Save Session State

Persist the current working session state for later restoration via `/harness-resume`.

## Parameters

- `$ARGUMENTS`: Optional `--note "custom note"` to append to session record

## Execution Steps

1. **Collect Current State**:
   - Read `.harness/feature_list.json` to get current status of all features
   - Check current git status (uncommitted changes)
   - Review work done in this session

2. **Generate Session File**:
   - Create directory `.harness/sessions/` (if not exists)
   - Filename format: `YYYY-MM-DD-{short-id}-session.md`
   - Write with following structure:

   ```markdown
   # Session Record — {date}

   ## Work Content (What WORKED)
   - {items successfully completed in this session}

   ## Issues Record (What Did NOT Work)
   - {problems encountered and failed attempts}

   ## File Changes (Current State of Files)
   - Modified: {file list}
   - Added: {file list}
   - Deleted: {file list}

   ## Decisions Made
   - {key technical decisions and their rationale}

   ## Blockers
   - {current blocking issues, or "none"}

   ## Exact Next Steps
   - {specific next operation, including feature ID and expected action}

   ## Notes
   - {custom note provided via --note, or "none"}
   ```

3. **Append Change Log**:
   - Append one JSON record to `.harness/changes/change-log.jsonl` (field definitions in `.harness/wiki/data-model.md`):
   ```json
   {"ts":"ISO 8601","change":"save-session","feature":"F001","stage":"save","action":"save","files":[],"tests":"","coverage":"","review":"","commit":""}
   ```

4. **Update progress.txt**:
   - Append one progress record line:
   ```
   [{date}] Session saved | Features: {passed}/{total} | Note: {note}
   ```

5. **Output Save Confirmation**.

## Output Format

```
## Session Saved ✓

- Session file: .harness/sessions/{filename}
- Change log: Appended to change-log.jsonl
- Progress record: Updated progress.txt

### Session Summary
- Processed Feature: F00X
- File changes: {N} files
- Next steps: {specific operation}

Run `/harness-resume --latest` to restore in next session.
```
