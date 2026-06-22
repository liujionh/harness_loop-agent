---
description: Harness framework self-test — 6-phase mechanical verification of framework integrity
---

# /harness-self-test

Mechanically verify Harness framework integrity. Does not depend on any target project code, only checks the harness itself.

## Quick Execution (Recommended)

Run executable self-test script:

```bash
python .claude/scripts/harness-self-test.py
```

Supported parameters:
- `--json`: Output machine-readable JSON
- `--phase N`: Run only specified phase

Script implements complete 6-phase checks. If script is unavailable (e.g., new environment), follow manual steps below.

## Manual Execution Steps

Execute the following 6 phases in order, each phase outputs PASS or FAIL:

### Phase 1: File Integrity

Check all required files exist:

**Agents (7)**:
- `.claude/agents/harness-owner.md`
- `.claude/agents/harness-initializer.md`
- `.claude/agents/harness-coder.md`
- `.claude/agents/harness-reviewer.md`
- `.claude/agents/harness-verifier.md`
- `.claude/agents/harness-gatekeeper.md`
- `.claude/agents/harness-autopilot.md`

**Commands (10)**:
- `.claude/commands/harness-init.md`
- `.claude/commands/harness-analyze.md`
- `.claude/commands/harness-code.md`
- `.claude/commands/harness-review.md`
- `.claude/commands/harness-verify.md`
- `.claude/commands/harness-status.md`
- `.claude/commands/harness-save.md`
- `.claude/commands/harness-resume.md`
- `.claude/commands/harness-autopilot.md`
- `.claude/commands/harness-self-test.md`

**Skills (6)**:
- `.claude/skills/harness-coding/SKILL.md`
- `.claude/skills/harness-context/SKILL.md`
- `.claude/skills/harness-debugging/SKILL.md`
- `.claude/skills/harness-review/SKILL.md`
- `.claude/skills/harness-session/SKILL.md`
- `.claude/skills/harness-verification/SKILL.md`

**Rules (5)**:
- `.claude/rules/pipeline-gates.md`
- `.claude/rules/coding-invariants.md`
- `.claude/rules/context-budget.md`
- `.claude/rules/error-handling.md`
- `.claude/rules/security-hardening.md`

**Hooks (10)**:
- `.claude/hooks/on-stop.py`
- `.claude/hooks/on-file-change.py`
- `.claude/hooks/validate-feature-write.py`
- `.claude/hooks/create-change-dir.py`
- `.claude/hooks/generate-summary.py`
- `.claude/hooks/append-changelog.py`
- `.claude/hooks/diff-stat.py`
- `.claude/hooks/security-scan.py`
- `.claude/hooks/smoke-test.py`
- `.claude/hooks/consistency-check.py`

**Scripts (6)**:
- `.claude/scripts/harness-self-test.py`
- `.claude/scripts/benchmark-runner.py`
- `.claude/scripts/trajectory.py`
- `.claude/scripts/run_command.py`
- `.claude/scripts/coverage_check.py`
- `.claude/scripts/clean_runtime_state.py`

**Config + Context + Wiki**:
- `.harness/config/harness.json`
- `.harness/context/L1-core.md`
- `.harness/context/L2-analyze.md`
- `.harness/context/L2-coding.md`
- `.harness/context/L2-review.md`
- `.harness/context/L3-deep/api-reference.md`
- `.harness/context/L3-deep/testing-patterns.md`
- `.harness/wiki/architecture.md`
- `.harness/wiki/conventions.md`
- `.harness/wiki/data-model.md`
- `.harness/wiki/system-topology.md`
- `.harness/benchmarks/todo-benchmark.json`
- `.harness/benchmarks/knowledge-discovery.json`

PASS condition: All files exist.

### Phase 2: Config Parseable

- `.harness/config/harness.json` parseable by `python -c "import json; json.load(open('.harness/config/harness.json'))"`
- JSON contains required fields: `version`, `project`, `quality_gates`, `pipeline`, `context`, `agents`, `autopilot`
- `quality_gates` contains: `security_scan_command`, `consistency_check_command`
- `language_profiles` exists and each profile contains: `build_command`, `test_command`, `min_coverage`
- `pipeline` contains: `required_gates`
- `autopilot` contains: `max_coder_retries`, `max_verify_retries`, `max_consecutive_fails`

PASS condition: JSON parseable and required fields complete.

### Phase 3: Hooks Executable

- All 10 `.py` hook files compilable by `python -c "import py_compile; py_compile.compile('path')"`
- `security-scan.py` running `python .claude/hooks/security-scan.py` returns exit code 0
- `consistency-check.py` running `python .claude/hooks/consistency-check.py` reports no import errors

PASS condition: All hooks compile, security-scan exit 0, consistency-check can start.

### Phase 4: Cross-Reference Consistency

- File pointed to by `context.L1_file` in `harness.json` exists
- All files in `context.L2_files` in `harness.json` exist
- For `*_command` fields starting with `python .claude/hooks/` in `quality_gates` of `harness.json`, script files exist:
  - `security_scan_command`
  - `diff_command`
  - `smoke_test_command`
  - `consistency_check_command`
  - Non-Python script commands (like `npm audit`, `npm run build`) only checked for non-empty, not file existence
- `pipeline` in `harness.json` should not contain commands pointing to non-existent scripts (like removed `repomap_command`)
- All scripts referenced in hooks registration in `.claude/settings.json` exist
- autopilot field definitions in `data-model.md` match `harness.json`

PASS condition: All cross-references point to existing files/fields.

### Phase 5: Agent Consistency

- `disallowedTools` in `harness-reviewer.md` includes `Edit` and `Write`
- `disallowedTools` in `harness-gatekeeper.md` includes `Edit` and `Write`
- `harness-coder.md` has "skip if file not exist" fault tolerance when referencing failure-log
- `harness-verifier.md` explicitly states no retry execution
- `harness-verifier.md` phase count is 8 (consistent with verification skill, verify command)
- `harness-verifier.md` distinguishes required/optional gates and SKIP rules
- `harness-autopilot.md` reads retry config from harness.json (not hardcoded)
- `harness-autopilot.md` reads quality gates from harness.json (not hardcoded commands)

PASS condition: All Agent constraints match configuration.

### Phase 6: Runtime State Clean

- `.harness/.session-changes.txt` is empty or does not exist
- `status` field in `.harness/.dirty-marker.json` is not `"dirty"` (or file does not exist)
- `.harness/progress.txt` contains no stale records from target project
- `.harness/changes/` directory exists

PASS condition: runtime state is clean.

## Output Format

```
Harness Self-Test Report
━━━━━━━━━━━━━━━━━━━━━━━
Phase 1 File Integrity:    ✅ PASS (55/55) / ❌ FAIL (missing: ...)
Phase 2 Config Parseable:   ✅ PASS / ❌ FAIL (reason)
Phase 3 Hooks Executable:   ✅ PASS (10/10) / ❌ FAIL (compile error in ...)
Phase 4 Cross-References:   ✅ PASS / ❌ FAIL (broken ref: ...)
Phase 5 Agent Consistency:  ✅ PASS / ❌ FAIL (issue: ...)
Phase 6 Runtime State:      ✅ PASS / ❌ FAIL (stale: ...)
━━━━━━━━━━━━━━━━━━━━━━━
Overall: ✅ ALL PASS / ❌ N FAILURES
```
