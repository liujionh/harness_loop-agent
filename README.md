# Harness Engineering

Multi-Agent Coding Pipeline for Claude Code. Provide a project description, and it automatically decomposes requirements, writes code via TDD, performs quality verification, all without human intervention.

## What It Is

Harness is not a model—it's the infrastructure wrapping the model. A bare LLM is a CPU without memory and disk; Harness is the operating system.

This system is built on a core insight: **The capability bottleneck of Agents is not in the model, but in the infrastructure wrapping the model.** With the same model, a different Harness can produce order-of-magnitude differences in output quality.

## Core Design Principles

The entire system is built around four principles:

| Principle | Implementation |
|------|---------|
| **Separation of Doing and Judging** | The Agent writing code cannot review its own code—Reviewer is physically isolated (Write/Edit disabled) |
| **Structured State** | feature_list.json uses JSON rather than Markdown so models don't "accidentally" modify structure |
| **Mechanized Quality Gates** | All gates use exit code = 0 as the only pass condition, zero subjective judgment |
| **Layered Context Loading** | L1/L2/L3 three layers, fill rate controlled below 40%, beyond which output quality degrades |

Design points for the autonomous loop driver:

| Mechanism | Purpose |
|------|------|
| Bash Loop + Fresh Context | Clears conversation history each iteration to avoid long context pollution |
| Stop Hook Mandatory Verification | Must run gates before finishing, cannot skip |
| Event Log + Checkpoint | Resume from checkpoints, cross-session recovery |
| Triple Independent Verification | G4/G5 gates use 3 independent AIs to verify once each, eliminating single-verification bias |
| Circuit Breaker | Auto-stop after 3 consecutive failures to prevent wasting money |

## Two Usage Modes

### Mode 1: Autopilot (Recommended)

Just tell me what project you want to build, I'll run the entire pipeline automatically:

```
You: Build a user management system with JWT authentication, including registration, login, user profile, and role permissions
Me: Auto-decompose requirements → TDD coding per feature → quality verification → delivery report
```

Or use the command:

```
/harness-autopilot a user management system with JWT authentication
```

### Mode 2: Step-by-Step

Manually control each phase, suitable for scenarios requiring human review:

```
/harness-init [requirement description]     # Initialize, generate feature_list.json
/harness-analyze [description]      # Phase 1: Requirement Analysis
/harness-code [--feature F001]  # Phase 2+3: Planning + TDD Coding
/harness-review [--feature F001] # Phase 4: Code Review
/harness-verify              # Phase 5: Quality Gate Verification
/harness-status [--verbose]  # Check progress anytime
/harness-save                # Save current state
/harness-resume [--latest]   # Resume last session
```

## 6-Phase Pipeline

```
Phase 1: Requirement Analysis → Phase 2: Auto Planning → Phase 3: TDD Coding
                                            ↓
Phase 6: Delivery Confirmation ← Phase 5: Verification Pass ← Phase 4: Review Check
```

| Phase | Executor | Output |
|------|--------|------|
| Requirement Analysis | Initializer Agent | feature_list.json (task breakdown) |
| Auto Planning + Coding | Coder Agent | Source code + tests + git commit |
| Review Check | Reviewer Agent (read-only) | review_v{N}.md (severity rating) |
| Verification Pass | Verifier Agent | verify_report.md (PASS/FAIL) |
| Delivery Confirmation | Owner Agent | summary.md (delivery summary) |

## Agent Architecture

```
                    ┌──────────────┐
                    │   Owner     │ Orchestration hub, 6-phase dispatch
                    └───────┬──────┘
           ┌─────────────┼─────┼───────────┐
           ↓           ↓       ↓           ↓
     ┌───────────┐ ┌─────────┐ ┌──────────┐ ┌────────────┐
     │Initializer│ │ Coder  │ │Reviewer│ │ Verifier │
     │ Requirement │ │TDD     │ │Read-only│ │8-phase    │
     │ Analysis  │ │Coding  │ │Review  │ │Gates      │
     └───────────┘ └─────────┘ └──────────┘ └────────────┘
                   ↑
           ┌──────────────────┐
           │  Gatekeeper   │ Phase entry evaluation G1-G5 (read-only)
           └──────────────────┘
                        ↑
                  ┌───────────┐
                  │Autopilot │ Autonomous loop, auto-schedule above Agents
                  └───────────┘
```
| Agent | Model | Responsibility | Key Constraint |
|-------|------|------|---------|
| Owner | Opus | Orchestration hub, human confirmation points in step-by-step mode | Does not write code |
| Initializer | Opus | Requirement analysis, generate feature_list.json | Does not write code |
| Coder | Sonnet | 12-step TDD coding protocol | feature_list.json only modify passes/notes |
| Reviewer | Opus | Three-phase review (standards/tests/quality) | Write/Edit hard-blocked |
| Gatekeeper | Opus | Phase entry evaluation G1-G5 | Write/Edit hard-blocked |
| Verifier | Sonnet | 8-phase quality gate pipeline | Zero subjective judgment, exit code = 0 |
| Autopilot | Sonnet | Autonomous loop scheduler | No human intervention required |

## Quality Gates

All gates are mechanistically verified, zero subjective judgment:

| Gate | Pass Condition |
|------|---------|
| Build | `npm run build` exit code = 0 |
| TypeCheck | `npx tsc --noEmit` exit code = 0 |
| Lint | `npm run lint` exit code = 0 (optional) |
| Tests | All pass + coverage >= 80% |
| Consistency | `consistency_check_command` exit code = 0 (cross-file consistency) |
| Security | `security_scan_command` exit code = 0 (secret leakage scan) |
| Smoke | `smoke_test_command` exit code = 0 (optional, runtime endpoint check) |
| Diff | Only expected files changed (optional) |

## Context Management

When context fill rate exceeds 40%, output quality rapidly degrades. We use three-layer loading control:

```
L1 Resident Layer (< 500 tokens)    → Auto-load each session, project name/iron rules/Agent routing
L2 Phase Layer (< 2000 tokens)       → Load only when entering specific phase, coding standards/review checklist
L3 Deep Layer (< 5000 tokens)        → Load only when feature involves >5 files
```

Additional optimizations:
- Complex features use explore sub-Agent to isolate context (return only 1000-2000 token summary)
- Read last 5 entries from failure-log at startup (memory recall, actively avoid known failure patterns)
- Cross-verify progress.txt with git log (state consistency check)

## Project Structure

```
.claude/
├── agents/            # 7 Agent definitions
│   ├── harness-owner.md        Orchestration hub
│   ├── harness-initializer.md  Requirement analysis
│   ├── harness-coder.md        TDD coding (12-step protocol)
│   ├── harness-reviewer.md     Read-only review
│   ├── harness-gatekeeper.md   Phase entry evaluation G1-G5 (read-only)
│   ├── harness-verifier.md     8-phase quality gates
│   └── harness-autopilot.md    Autonomous loop scheduler
│
├── commands/          # 10 user commands
│   ├── harness-init.md         Initialize project
│   ├── harness-analyze.md      Requirement analysis
│   ├── harness-code.md         TDD coding
│   ├── harness-review.md       Code review
│   ├── harness-verify.md       Quality verification
│   ├── harness-status.md       Progress dashboard
│   ├── harness-save.md         Save state
│   ├── harness-resume.md       Resume session
│   ├── harness-autopilot.md    Autopilot mode entry
│   └── harness-self-test.md    Framework self-test
│
├── skills/            # 6 skill SOPs
│   ├── harness-coding/         Coding phase workflow
│   ├── harness-context/        Context loading rules
│   ├── harness-review/         Review phase workflow
│   ├── harness-verification/   Verification phase workflow
│   ├── harness-session/        Session management
│   └── harness-debugging/      Debugging workflow
│
├── rules/             # 5 rule constraints
│   ├── pipeline-gates.md       Phase transition conditions
│   ├── coding-invariants.md    Coding hard constraints
│   ├── context-budget.md       Context budget
│   ├── error-handling.md       Unified error handling
│   └── security-hardening.md   OWASP Top 10 checks
│
└── hooks/             # Python automation scripts
    ├── on-stop.py               Session end detection
    ├── on-file-change.py        File change tracking
    ├── validate-feature-write.py feature_list.json guardian
    ├── create-change-dir.py     Change directory creation
    ├── generate-summary.py      Delivery summary generation
    ├── append-changelog.py      Changelog appending
    ├── diff-stat.py             Cross-platform diff gate
    ├── smoke-test.py             Runtime smoke test
    ├── consistency-check.py     Cross-file consistency verification
    └── security-scan.py         Security pattern scan (cross-platform)

.harness/
├── config/
│   └── harness.json             Gate commands + pipeline parameters + autopilot configuration
├── context/
│   ├── L1-core.md               Session resident (< 500 tokens)
│   ├── L2-analyze.md            Requirement analysis guide
│   ├── L2-coding.md             Coding standards
│   ├── L2-review.md             Review checklist
│   └── L3-deep/                 Deep context (load on demand)
├── wiki/                        Knowledge base (architecture/conventions/data model/topology)
├── changes/                     Change records (runtime generated)
├── feature_list.json            Main task tracker
├── progress.txt                 Cross-session progress notes
├── failure-log.jsonl            Failure lessons (ratchet mechanism)
├── benchmarks/                  Benchmark definitions
└── trajectories/                Run trajectory records (JSONL)

plans/                           Project plans (e.g., studyscout-mvp-plan.md)
src/                             Application source code (generated by harness)
tests/                           Test code (TDD generated)
```

## Iron Rules

1. One feature at a time
2. Write tests before implementation (TDD RED → GREEN)
3. feature_list.json only modify `passes` and `notes`
4. All quality gates mechanistically verified (exit code = 0)
5. Review loop upper limits: analysis 3 rounds, coding 2 rounds
6. Context fill rate < 40%
7. Read last 5 entries from failure-log at startup (memory recall)
8. Complex features (>5 files) use explore sub-Agent to isolate context

## Coding Standards

1. **Think Before Coding** — State assumptions clearly, ask when uncertain, raise multiple interpretations
2. **Simplicity First** — Minimum code to solve problems, rewrite if 200 lines can be 50 lines
3. **Surgical Changes** — Only touch what must be touched, no "incidental" refactoring
4. **Goal-Driven** — Transform each task into verifiable goals, loop until confirmed

## Safety Mechanisms

- Token Budget Circuit Breaker — Prevent autonomous loop from wasting money
- Consecutive Failure Circuit Breaker — Auto-stop after 3 consecutive FAILs
- BLOCKED Signal — Agent proactively requests human intervention when encountering unsolvable problems
- Reviewer Physical Isolation — Write/Edit tools hard-blocked, cannot modify code
- Security Scan — `security_scan_command` scans for secret leakage patterns with cross-platform scripts, only passes when exit code = 0

## Unified Error Handling

All APIs use a unified envelope format:

```typescript
// Success
{ success: true, data: T, error: null, meta?: { total, page, limit } }

// Failure
{ success: false, data: null, error: { code: string, message: string } }
```

Error codes: `VALIDATION_ERROR` | `UNAUTHORIZED` | `FORBIDDEN` | `NOT_FOUND` | `CONFLICT` | `RATE_LIMITED` | `INTERNAL_ERROR` | `SERVICE_UNAVAILABLE`

## Current Status

Harness v1.3 framework is ready, validated through regression testing on two benchmark projects (todo-benchmark / knowledge-discovery).

Completed work:
- 7 Agent definitions (Owner + Initializer + Coder + Reviewer + Gatekeeper + Verifier + Autopilot)
- 10 command entry points
- 6 skill SOPs
- 5 rule constraints
- 10 Python automation hooks
- L1/L2/L3 layered context
- Knowledge base (architecture/conventions/data model/topology)
- Memory recall mechanism (failure-log → read at startup)
- Sub-Agent context isolation (explore sub-agent delegation)
- Autonomous loop driver (in-session one-stop mode)
- Benchmark regression runner (benchmark-runner.py)
- Trajectory recording module (trajectory.py)
- Framework self-test script (harness-self-test.py)
- Cross-file consistency check system (consistency-check.py)
- Multi-language support (TypeScript / Python / Go language_profiles)

Next steps: Run `/harness-autopilot` with a new project description, or run `python .claude/scripts/benchmark-runner.py verify` with benchmark projects.
