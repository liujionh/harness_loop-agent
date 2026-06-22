---
name: harness-session
description: Harness session management skill — Defines startup sequence, state read/write protocol, and session end procedures
origin: harness
---

# Session Management Skill

## Applicable Scenarios
- At start of each Harness Agent session
- When state needs to persist across sessions
- When session ends and context needs saving

## Startup Sequence (must execute each session)

```
1. pwd — Confirm working directory
2. git log --oneline -10 — Understand recent changes
3. Read .harness/progress.txt — Understand last progress
4. Read .harness/feature_list.json — Understand task status
5. Read .harness/config/harness.json — Understand configuration
6. **Memory feed**: Read last 5 records from .harness/failure-log.jsonl (skip if file doesn't exist), extract failure lessons relevant to current task
7. **State consistency verification**: Compare commit SHA from last progress.txt record with git log -1 --format=%H
   - Consistent: Continue normally
   - Inconsistent: Last session didn't end normally, prompt user to confirm restore point
8. Check .harness/.dirty-marker.json — If exists, last session wasn't saved
   - Prompt user: Last session has unsaved changes, suggest running /harness-resume --latest
9. Clear .harness/.session-changes.txt — Start new file change tracking
```

## State Read/Write Protocol

### feature_list.json
- **Creator**: harness-initializer
- **Modification rules**:
  - harness-coder: Can only modify `passes` (boolean) and `notes` (string)
  - harness-autopilot: Can modify `notes` (append review conclusions like `review: APPROVED v1`)
  - harness-reviewer: Cannot modify (read-only)
  - harness-verifier: Cannot modify (read-only)
  - harness-owner: Cannot modify (read-only)
- **Forbidden operations**: Delete features, add features, modify id/feature/test_steps/depends_on/priority

### progress.txt
- **Format**: Append-only, one section per session
- **Template**:
  ```
  === Session {date} #{number} ({Agent role}) ===
  Target: {target feature or task}
  - What worked: {what was effective}
  - What didn't: {what failed}
  - Files changed: {file list}
  - Next: {next step suggestion}
  ```
- **Size control**: Archive old content to session files to maintain information freshness

### change-log.jsonl
- **Format**: One JSON record per line, append-only
- **Standard fields** (based on `.harness/wiki/data-model.md`):
  ```json
  {
    "ts": "ISO 8601 timestamp",
    "change": "Change name (e.g., feat-user-auth)",
    "feature": "Feature ID (e.g., F001)",
    "stage": "Current phase (analyze/code/review/verify/deliver)",
    "action": "Action (implement/fix/review/save)",
    "files": ["changed file list"],
    "tests": "Test results (e.g., 5/5)",
    "coverage": "Coverage (e.g., 92%)",
    "review": "Review conclusion (APPROVED/NEEDS_CHANGES)",
    "commit": "Git commit hash"
  }
  ```
- **Required fields**: ts, change, feature, stage, action
- **Optional fields**: files, tests, coverage, review, commit

## Git Commit Format

```
<type>(<scope>): <description>

Harness-Feature-ID: F{ID}
```

- type: feat / fix / refactor / test / docs / chore
- Must include `Harness-Feature-ID` trailer
- Can add Constraint/Rejected/Directive trailer for important decisions

## Session End Procedure

```
1. Update progress.txt (append current session record)
2. If code changes → git commit (with trailer)
3. Write session file to .harness/sessions/
4. Append change-log.jsonl (if changes exist)
   - Use script: `echo '<json-line>' | python .claude/hooks/append-changelog.py --stdin`
5. Update summary.md (if needed)
6. Clean up temporary files:
   - Delete .harness/.dirty-marker.json
   - Delete .harness/.session-changes.txt
```

## Hooks Integration

Project has configured the following automatic hooks (see `.claude/settings.json`):

| Hook Event | Trigger Condition | Script | Function |
|------------|-------------------|--------|----------|
| Stop | When session ends | `.claude/hooks/on-stop.py` | Detect unsaved changes, write dirty marker, prompt save |
| PostToolUse | After Write/Edit | `.claude/hooks/on-file-change.py` | Automatically track files modified in this session |
| PreToolUse | Before Write/Edit | `.claude/hooks/validate-feature-write.py` | Guard feature_list.json write compliance |

**File change tracking**:
- Files modified in this session are automatically recorded in `.harness/.session-changes.txt` (paths with `.harness/` prefix)
- Format: `ISO8601 timestamp|file path`, each file recorded only once
- `/harness-save` reads this file to generate session summary
- Internal `.harness/` file changes not tracked (avoid loops)

**Dirty marker mechanism**:
- When session ends abnormally, `on-stop.py` creates `.harness/.dirty-marker.json`
- Next session startup sequence detects this file, prompts user to restore

## Session File Format

```markdown
# Session Record — {date} {Agent role}

## Goal
{Goal feature or task for this session}

## Successes
- {List specifically}

## Failures
- {List specifically}

## Current File Status
| File | Status | Description |
|------|--------|-------------|
| src/a.ts | Added | ... |
| tests/a.test.ts | Modified | ... |

## Decisions Recorded
- {Record important decisions and reasons}

## Blockers
- {List unresolved issues}

## Next Steps
- {Clear next action}
```
