# Harness Engineering Project

> This file provides guidance to Claude Code when working with code in this repository.

## Project Overview

Harness Engineering System v1.3 — Multi-Agent Coding Pipeline built for Claude Code.

Tech Stack: TypeScript / Node.js / npm

## Harness Index (Map, Not Encyclopedia)

### Agents
| Agent | Path | Responsibility |
|-------|------|------|
| Owner | .claude/agents/harness-owner.md | Orchestration hub, 6-phase dispatch |
| Initializer | .claude/agents/harness-initializer.md | Project bootstrap, create feature_list.json |
| Coder | .claude/agents/harness-coder.md | 12-step coding protocol, TDD-driven, includes cross-file consistency protection |
| Reviewer | .claude/agents/harness-reviewer.md | Three-phase review, severity rating (read-only) |
| Verifier | .claude/agents/harness-verifier.md | 8-phase quality gate pipeline (includes consistency check) |
| Gatekeeper | .claude/agents/harness-gatekeeper.md | Phase entry evaluation G1-G5, includes G2 consistency quick check (read-only) |
| Autopilot | .claude/agents/harness-autopilot.md | Full autonomous execution: initialization→coding→review→verification→delivery |

### Commands
| Command | Description |
|------|------|
| `/harness-init [description]` | Initialize project, generate feature_list.json |
| `/harness-analyze [description]` | Phase 1: Requirement Analysis |
| `/harness-code [--feature F001]` | Phase 2+3: Planning + Coding |
| `/harness-review [--feature F001]` | Phase 4: Review Check |
| `/harness-verify` | Phase 5: Verification Pass |
| `/harness-status [--verbose]` | Progress Dashboard |
| `/harness-save` | Save session state |
| `/harness-resume [--latest]` | Resume session |
| `/harness-autopilot [project description]` | Full autonomous execution, no human intervention required |
| `/harness-self-test` | Harness framework self-test (6-phase mechanized verification, executable script version) |

### State Files
| File | Description |
|------|------|
| .harness/feature_list.json | Main task tracker (JSON, models won't accidentally modify) |
| .harness/progress.txt | Cross-session progress notes (append-only) |
| .harness/config/harness.json | Quality gates, pipeline parameters, autopilot configuration |
| .harness/shared_dependencies.md | Cross-feature shared contracts (type definitions, API contracts) |
| .harness/repomap.md | ~~Removed~~ repomap functionality replaced by shared_dependencies.md + consistency-check.py |

### Scripts (v1.3 Added)
| Script | Description |
|------|------|
| .claude/scripts/harness-self-test.py | Framework self-test script (`--json` outputs machine-readable results) |
| .claude/scripts/benchmark-runner.py | Benchmark regression runner (`verify`/`list`/`stats`) |
| .claude/scripts/trajectory.py | Structured trajectory recording module (JSONL format) |
| .claude/scripts/harness-audit.py | 7-dimension framework scoring (tool coverage/context efficiency/quality gates/memory persistence/evaluation coverage/security protection/cost efficiency) |
| .claude/scripts/failure-log-manager.py | failure-log archival, aggregation, and sliding window management (`tail`/`archive`/`summary`/`clean`) |

### Benchmarks (v1.3 Added)
| File | Description |
|------|------|
| .harness/benchmarks/todo-benchmark.json | TypeScript/Express/Next TODO full-stack (8 features) |
| .harness/benchmarks/knowledge-discovery.json | FastAPI/Next knowledge discovery app (12 features) |
| .harness/trajectories/*.jsonl | Trajectory records (structured events per run) |

### Rules
| Rule | Description |
|------|------|
| .claude/rules/pipeline-gates.md | Pipeline gate rules |
| .claude/rules/coding-invariants.md | Coding hard constraints |
| .claude/rules/context-budget.md | Context budget rules |
| .claude/rules/error-handling.md | Unified error handling rules |
| .claude/rules/security-hardening.md | Security hardening rules (OWASP Top 10) |

### Hooks (v1.2 Added)
| Hook | Description |
|------|------|
| .claude/hooks/consistency-check.py | Cross-file consistency verification (import paths, model field names, constructor parameters, type imports) |
| .claude/hooks/smoke-test.py | Runtime smoke test |
| .claude/hooks/security-scan.py | Security pattern scan |
| .claude/hooks/diff-stat.py | Change scope statistics |

### Language Profiles (v1.3 Added)
| Language | Config Key | Includes |
|------|--------|------|
| TypeScript | `language_profiles.typescript` | build/typecheck/lint/test commands, skeleton template, coverage exclusion rules |
| Python | `language_profiles.python` | py_compile/mypy/ruff/pytest commands, skeleton template |
| Go | `language_profiles.go` | go build/vet/test commands, skeleton template |

Initializer reads `project.language` from `harness.json` to select the corresponding profile, automatically configuring gate commands and project skeleton.

## 6-Phase Pipeline

```
Phase 1: Requirement Analysis → Phase 2: Auto Planning → Phase 3: Coding Implementation (TDD)
                                            ↓
Phase 6: Delivery Confirmation ← Phase 5: Verification Pass ← Phase 4: Review Check
```

## Layered Context Loading

| Layer | File | Load Timing |
|------|------|---------|
| L1 Resident | `.harness/context/L1-core.md` | Auto-load each session (referenced by this file) |
| L2 Requirement Analysis | `.harness/context/L2-analyze.md` | Load when entering Phase 1 (Requirement Analysis) |
| L2 Coding | `.harness/context/L2-coding.md` | Load when entering Phase 2-3 (Coding) |
| L2 Review | `.harness/context/L2-review.md` | Load when entering Phase 4 (Review) |
| L3 Deep | `.harness/context/L3-deep/*.md` | Load on demand when Agent determines need |

## Core Constraints

- One feature at a time
- Write tests before implementation (TDD RED → GREEN)
- feature_list.json can only modify `passes` and `notes` fields
- All quality gates mechanistically verified (exit code = 0)
- Review loop upper limits: analysis 3 rounds, coding 2 rounds
- Gatekeeper entry evaluation cannot be skipped (G1-G5 must all PASS)
- Context window fill rate controlled below 40%
- Autopilot total upper limit 12 features, 8 features per batch, auto-batch when exceeded

## Coding Standards
1. Think Before Coding
Don't jump to conclusions. Don't hide confusion. State trade-offs.

Before implementing:
State your assumptions clearly. If unsure, ask.
If there are multiple interpretations, raise them—don't silently choose.
If there's a simpler approach, state it. Push back when necessary.
If something is unclear, stop. State what's confusing. Ask.

2. Simplicity First
Only the minimum code to solve the problem. No speculative features.

Beyond what's requested, no other features.
No abstractions for one-off code.
No “flexibility” or “configurability” unless explicitly requested.
No error handling for impossible scenarios.
If you wrote 200 lines when 50 would do, rewrite.
Ask yourself: “Would a senior engineer say this is too complex?” If so, simplify.

3. Surgical Changes
Only touch what you must touch. Only clean up your own mess.
When editing existing code:
Don't “improve” adjacent code, comments, or formatting.
Don't refactor what isn't broken.
Match existing style even if you'd do it differently.
If you find unrelated dead code, mention it—don't delete.
When your changes create orphans:
Remove imports/variables/functions that your changes made unused.
Unless asked, don't delete existing dead code.
Tests: Every line of change should trace directly to user request.

4. Goal-Driven Execution
Define success criteria. Loop until confirmed.
Transform tasks into verifiable goals:
“Add validation” → “Write tests for invalid input, then make them pass”
“Fix bug” → “Write a test that reproduces it, then make it pass”
“Refactor X” → “Ensure tests pass before and after”
For multi-step tasks, propose a brief plan:
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]

## Project Switching Workflow

Follow this process before starting each new project to ensure clean project isolation:

```
# 1. Confirm on master, clean workspace
git status

# 2. Create new branch
git checkout -b project/{project-name}

# 3. Run /harness-autopilot or step-by-step commands
#    Application code will be generated in repo root

# 4. After project completion, commit project branch artifacts
git add package.json package-lock.json tsconfig.json jest.config.* eslint.config.* .env.example .gitignore README.md src web tests data
# To preserve Harness audit records, feature_list can be added normally, ignored runtime records must use -f
git add .harness/feature_list.json 2>nul || true
git add -f .harness/progress.txt .harness/changes/ 2>nul || true
git commit -m "feat: implement {project-name}"

# 5. Switch back to master
git checkout master
# → tracked application code (src/web/tests/package.json etc.) automatically disappears

# 6. Clean runtime state (not controlled by branches)
python .claude/scripts/clean_runtime_state.py

# 7. Start next project
git checkout -b project/{new-project-name}
```

**Important Notes:**
- **DO NOT** use `git clean -fd` (deletes useful directories like `.harness/plans/`)
- **DO NOT** use `git clean -fdX` (deletes local permissions like `.claude/settings.local.json`)
- Ignored artifacts like `node_modules/`/`dist/` won't disappear with branch switching, just delete manually
- `.harness/feature_list.json` is project-specific, commit and track normally
- `.harness/progress.txt` and `.harness/changes/` are ignored by `.gitignore`; use `git add -f` to preserve audit records
