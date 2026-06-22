# System Topology

> Module dependencies and data flow, for Agents to quickly understand system structure.

## Overall Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Claude Code                       │
│                                                     │
│  User Input → Command → Agent → Skill → Hook → FS  │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## 6-Phase Pipeline Data Flow

```
User Requirement
   │
   ▼
[/harness-init] ──→ harness-initializer
   │                     │
   │                     ├─→ .harness/feature_list.json
   │                     ├─→ .harness/changes/{name}/analysis/spec.md
   │                     ├─→ .harness/changes/{name}/analysis/tasks.md
   │                     └─→ Project skeleton (package.json, tsconfig.json, src/, tests/)
   │
   ▼
[/harness-analyze] ──→ harness-initializer (analysis mode)
   │                     │
   │                     ├─→ Update feature_list.json
   │                     └─→ Update analysis/
   │
   ▼
[/harness-code] ──→ harness-coder
   │                     │
   │                     ├─→ L2-coding.md context
   │                     ├─→ src/ source files
   │                     ├─→ tests/ test files
   │                     ├─→ .harness/changes/{name}/coding/coding_report.md
   │                     ├─→ git commit (with Harness-Feature-ID trailer)
   │                     └─→ Hooks automatically track changed files
   │
   ▼ Auto trigger
[/harness-review] ──→ harness-reviewer (read-only)
   │                     │
   │                     ├─→ L2-review.md context
   │                     ├─→ Read spec.md + test_steps + git diff
   │                     └─→ .harness/changes/{name}/review/review_v1.md
   │
   ▼ APPROVED
[/harness-verify] ──→ harness-verifier
   │                     │
   │                     ├─→ Read harness.json config
   │                     ├─→ Run build → typecheck → lint → test → security → diff
   │                     └─→ .harness/changes/{name}/verification/verify_report.md
   │
   ▼ PASS
[/harness-status] ──→ harness-owner
                         │
                         ├─→ .harness/changes/{name}/summary.md (generate-summary.py)
                         ├─→ .harness/changes/change-log.jsonl (append-changelog.py)
                         └─→ User confirmation → Complete
```

## File Dependencies

### Files Read by Agents

| Agent | Must Read | Optional Files |
|-------|-----------|----------------|
| initializer | $ARGUMENTS / app_spec.txt | harness.json |
| coder | feature_list.json, progress.txt, target feature source code | L3-deep/* (on demand), wiki/* (on demand) |
| reviewer | spec.md, tasks.md, test_steps, git diff | L2-review.md |
| verifier | harness.json (gate config) | None |

### Files Written by Agents

| Agent | Write Files | Restrictions |
|-------|-------------|--------------|
| initializer | feature_list.json, spec.md, tasks.md, L1-core.md, project skeleton | Write at creation |
| coder | src/*, tests/*, passes/notes fields, progress.txt, coding_report.md | Only modify passes/notes |
| reviewer | review_v{N}.md | Read-only code, only write reports |
| verifier | verify_report.md | Only write reports |
| owner | summary.md, change-log.jsonl | Write at delivery phase |

## Hooks Trigger Chain

```
Write/Edit tool call
   │
   ├─→ [PreToolUse] validate-feature-write.py
   │      └─→ Check if writing/editing feature_list.json, block if violation (exit 1)
   │
   ├─→ [Execute Write/Edit]
   │
   └─→ [PostToolUse] on-file-change.py
          └─→ Append to .harness/.session-changes.txt

Session end
   │
   └─→ [Stop] on-stop.py
          ├─→ Detect git dirty → Write .dirty-marker.json
          └─→ Prompt to run /harness-save
```

## Directory Responsibility Map

```
.claude/                          ← Claude Code extensions (version control)
├── agents/    6 Agent definitions     ← WHO (who does it)
├── commands/  10 user commands        ← WHEN (when triggered)
├── skills/    6 skill SOPs            ← HOW (how to do)
├── rules/     5 rule constraints       ← CONSTRAINT (what not to do)
├── hooks/     8 automation scripts    ← AUTO (what to do automatically)
└── settings.json                     ← Configuration (permissions + hooks registration)

.harness/                         ← Runtime state (no version control)
├── config/    harness.json       ← Gate configuration
├── context/   L1/L2/L3          ← Layered context
├── wiki/      4 knowledge docs   ← Knowledge base
├── changes/   Change dirs + logs   ← Change management
└── sessions/  Session files       ← Cross-session recovery
```

## Key Paths

| Scenario | File Paths Involved |
|----------|---------------------|
| New requirement launch | command → initializer → feature_list.json → changes/{name}/analysis/ |
| Coding implementation | coder → src/*, tests/* → feature_list.json(passes) → git commit |
| Code review | reviewer → review_v{N}.md (doesn't touch source) |
| Quality verification | verifier → harness.json(gate commands) → bash exit code |
| Session recovery | progress.txt + sessions/ + .dirty-marker.json |
