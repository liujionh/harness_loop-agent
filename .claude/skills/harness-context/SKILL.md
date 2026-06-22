---
name: harness-context
description: Context loading skill — Defines layered context loading rules for the Harness system
origin: harness
---

# Context Loading Skill (harness-context)

> This skill defines the layered context loading rules for the Harness system, ensuring optimal context window utilization.

## Applicable Scenarios

All Agents must load context according to this skill's rules when executing tasks.

## Three-Layer Context System

### L1 — Session Resident Layer

- **Load Timing**: Automatically loaded at session start (via CLAUDE.md)
- **Content**:
  - Project name, tech stack
  - Harness index table (Agent/Command/State/Rules paths)
  - 6-phase pipeline overview
  - Feature statistics (N total, M passing)
- **Principle**: Only include information that never or rarely changes; no need to compress to save tokens
- **Files**: `CLAUDE.md` + `.harness/context/L1-core.md`

### L2 — Phase Trigger Layer

- **Load Timing**: Actively read when entering specific pipeline phase
- **Token Budget**: Unlimited (content detail priority)
- **Files**:
  | File | Load Timing | Content |
  |------|-------------|---------|
  | `L2-analyze.md` | Phase 1 Requirements Analysis | Requirements decomposition guide, feature granularity reference |
  | `L2-coding.md` | Phase 2+3 Coding | Coding standards, layered constraints, error handling patterns |
  | `L2-review.md` | Phase 4 Review | Review checklist, severity definitions, anti-patterns |
- **Principle**: Only load knowledge needed for current phase, discard after use
- **Agent Responsibility**: Agent reads when entering phase, does not retain when exiting phase

### L3 — Deep Context

- **Load Timing**: Only read when Agent determines necessary
- **Token Budget**: Unlimited (content detail priority)
- **Trigger Conditions** (load if any met):
  - Feature involves >5 files
  - Need to understand new system or complex architecture
  - L2 knowledge insufficient to solve problem
  - Involves performance-critical paths
  - Involves unfamiliar external APIs or third-party libraries
  - Involves cross-module integration
- **Files**:
  | File | Purpose |
  |------|---------|
  | `L3-deep/api-reference.md` | Complete API design reference |
  | `L3-deep/testing-patterns.md` | Testing strategies, fixture patterns |
- **Principle**: Load only when necessary, prioritize understanding code itself

## Loading Protocol

### When Entering Phase

```
1. Confirm current phase
2. Load corresponding L2 file
3. Evaluate if L3 needed:
   - Feature involves >5 files → Load
   - Encountering unfamiliar system → Load
   - Otherwise → Don't load
4. Read target feature details from feature_list.json
5. Begin execution
```

### Within Phase

```
- Prioritize reading interface/type definitions from code files themselves
- Read implementation details on demand
- If L2 context insufficient, load L3 on demand
- If feature involves >5 files, use Agent tool to delegate explore sub-agent for code search
  - Sub-agent prompt example: "Search all files related to {feature description}, return: 1) Related file list and each file's responsibility 2) Key interface/type definitions 3) Existing patterns and conventions. As detailed as possible."
  - Don't read these files one by one in main context (quality principle, prevents main context dilution of key information)
```

### When Exiting Phase

```
- No need to actively clean up context
- But phase boundaries can consider system compression (pipeline config compact_at_phase_boundary)
- Write important findings to progress.txt for subsequent Agent use
```

## Context Discipline (Iron Rules)

1. **Don't read all files at once** — Load on demand (quality principle, not cost-saving)
2. **Archive old progress.txt content to session files** — Maintain information freshness
3. **feature_list.json only read target feature** — Reduce interference, improve focus
4. **Code files prioritize reading interface/type definitions** — Read implementation details on demand
5. **Phase boundaries can compress** — When entering review from coding, can discard coding phase temporary exploration results

## Context Window Health

Output quality declines when fill rate exceeds 40%. Token consumption is not a constraint — better to spend more tokens than ensure context incomplete.

| Fill Rate | Status | Action |
|-----------|--------|--------|
| < 30% | Healthy | Normal operation |
| 30-40% | Attention | Control new information loading |
| 40-60% | Warning | Consider compression or archival |
| > 60% | Danger | Must compress, output quality already degraded |

**Compression strategies**:
- Remove processed information from context (rely on progress.txt to record key conclusions)
- Automatic compression at phase boundaries
- Keep only summaries for long files
