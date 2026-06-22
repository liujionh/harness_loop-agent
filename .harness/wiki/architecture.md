# Project Architecture Overview

> Architecture documentation for the Harness Engineering system, for Agents to understand overall project structure.

## System Goals

Build a multi-Agent coding pipeline system for Claude Code, constraining AI coding Agent behavior through a 6-phase pipeline (analysis→planning→coding→review→verification→delivery) to improve code quality and development efficiency.

## Core Design Principles

The entire system is built around four principles:

| Principle | Implementation |
|-----------|----------------|
| Separation of Doing and Judging | Four-element architecture (Rules/Skills/Wiki/Changes) + Owner Agent orchestration + Reviewer physical read-only |
| Structured State | Three-file model (feature_list.json + progress.txt + git) + Agent role separation |
| Mechanized Quality Gates | All gates use exit code = 0 as only judgment, zero subjective judgment |
| Context Window Management | L1/L2/L3 layered loading, fill rate controlled below 40% |

## Core Architecture

### Four-Element Support

```
Rules (Rule System)     — Tell Agents "what the standard is"
  ├── pipeline-gates.md    Pipeline gates
  ├── coding-invariants.md Coding hard constraints
  ├── context-budget.md    Context budget
  ├── error-handling.md    Unified error handling
  └── security-hardening.md Security hardening

Skills (Skill System)    — Tell Agents "how to do it"
  ├── harness-session/     Session management SOP
  ├── harness-coding/      Coding SOP (including 12-step protocol + change-driven testing)
  ├── harness-review/      Review SOP
  ├── harness-verification/ Verification SOP
  ├── harness-context/     Context loading SOP
  └── harness-debugging/   Debugging SOP

Wiki (Knowledge Base)     — Tell Agents "what the system is like"
  ├── architecture.md      This file
  ├── data-model.md        Data model
  ├── conventions.md       Team conventions
  └── system-topology.md   System topology

Changes (Change Management) — Record Agents "what was done"
  ├── change-log.jsonl     Audit log
  ├── {type}-{name}-{YYYYMMDD}/  Change directory per requirement
  └── sessions/            Session history files
```

### Agent Roles

```
harness-owner (orchestration hub)
  ├── Dispatch harness-initializer (requirements analysis)
  ├── Dispatch harness-coder (coding implementation)
  ├── Dispatch harness-reviewer (code review, read-only)
  ├── Dispatch harness-verifier (quality verification)
  └── Dispatch harness-gatekeeper (phase entry evaluation G1-G5, read-only)

harness-autopilot (autonomous mode, serializes all above Agents + Gatekeeper G1-G5)
```

### 6-Phase Pipeline

```
Phase 1: Requirements Analysis     →  Phase 2: Auto Planning     →  Phase 3: Coding Implementation(TDD)
(Initializer)                       (Coder built-in)               (Coder, 12-step protocol)
                                                                      ↓
Phase 6: Delivery Confirmation  ←   Phase 5: Verification Pass  ← Phase 4: Review Check
(Owner)                              (Verifier)                     (Reviewer, read-only)
```

Each phase boundary has Gatekeeper entry evaluation (G1-G5).

### State Management

Three-file model:
- `feature_list.json` — JSON format task tracker (models won't arbitrarily modify structure)
- `progress.txt` — Plain text progress notes (append-only)
- Git history — Persistent change record

## Technical Decisions

| Decision | Choice | Reason |
|----------|--------|--------|
| Config format | JSON | Models won't arbitrarily modify JSON structure |
| Progress format | Plain text | Flexible append, Agents can naturally read/write |
| Review independence | Read-only Agent | Separate doing and judging, prevent self-review from letting issues pass |
| Gate method | exit code | Non-mechanizable = invalid constraint, will gradually drift |
| Context loading | Layered L1/L2/L3 | Control fill rate below 40% |
