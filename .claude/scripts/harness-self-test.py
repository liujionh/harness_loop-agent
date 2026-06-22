#!/usr/bin/env python3
"""
harness-self-test.py — Mechanical Self-Test of Harness Framework Integrity

6-phase verification: file integrity, config parsing, hooks compilation, cross-references, agent consistency, runtime state.

Usage:
  python .claude/scripts/harness-self-test.py          # Human-readable output
  python .claude/scripts/harness-self-test.py --json   # Machine-readable JSON
  python .claude/scripts/harness-self-test.py --phase 3  # Run only specified phase
"""
import sys
import os
import json
import subprocess
import argparse
import re
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS_DIR = PROJECT_ROOT / ".harness"

REQUIRED_FILES = {
    "agents": [
        ".claude/agents/harness-owner.md",
        ".claude/agents/harness-initializer.md",
        ".claude/agents/harness-coder.md",
        ".claude/agents/harness-reviewer.md",
        ".claude/agents/harness-verifier.md",
        ".claude/agents/harness-gatekeeper.md",
        ".claude/agents/harness-autopilot.md",
    ],
    "commands": [
        ".claude/commands/harness-init.md",
        ".claude/commands/harness-analyze.md",
        ".claude/commands/harness-code.md",
        ".claude/commands/harness-review.md",
        ".claude/commands/harness-verify.md",
        ".claude/commands/harness-status.md",
        ".claude/commands/harness-save.md",
        ".claude/commands/harness-resume.md",
        ".claude/commands/harness-autopilot.md",
        ".claude/commands/harness-self-test.md",
    ],
    "skills": [
        ".claude/skills/harness-coding/SKILL.md",
        ".claude/skills/harness-context/SKILL.md",
        ".claude/skills/harness-debugging/SKILL.md",
        ".claude/skills/harness-review/SKILL.md",
        ".claude/skills/harness-session/SKILL.md",
        ".claude/skills/harness-verification/SKILL.md",
    ],
    "rules": [
        ".claude/rules/pipeline-gates.md",
        ".claude/rules/coding-invariants.md",
        ".claude/rules/context-budget.md",
        ".claude/rules/error-handling.md",
        ".claude/rules/security-hardening.md",
    ],
    "hooks": [
        ".claude/hooks/on-stop.py",
        ".claude/hooks/on-file-change.py",
        ".claude/hooks/validate-feature-write.py",
        ".claude/hooks/create-change-dir.py",
        ".claude/hooks/generate-summary.py",
        ".claude/hooks/append-changelog.py",
        ".claude/hooks/diff-stat.py",
        ".claude/hooks/security-scan.py",
        ".claude/hooks/smoke-test.py",
        ".claude/hooks/consistency-check.py",
    ],
    "scripts": [
        ".claude/scripts/harness-self-test.py",
        ".claude/scripts/benchmark-runner.py",
        ".claude/scripts/trajectory.py",
        ".claude/scripts/run_command.py",
        ".claude/scripts/coverage_check.py",
        ".claude/scripts/clean_runtime_state.py",
        ".claude/scripts/harness-audit.py",
        ".claude/scripts/failure-log-manager.py",
    ],
    "config": [
        ".harness/config/harness.json",
        ".harness/context/L1-core.md",
        ".harness/context/L2-analyze.md",
        ".harness/context/L2-coding.md",
        ".harness/context/L2-review.md",
        ".harness/context/L3-deep/api-reference.md",
        ".harness/context/L3-deep/testing-patterns.md",
        ".harness/context/L3-deep/shared-protocols.md",
        ".harness/wiki/architecture.md",
        ".harness/wiki/conventions.md",
        ".harness/wiki/data-model.md",
        ".harness/wiki/system-topology.md",
        ".harness/benchmarks/todo-benchmark.json",
        ".harness/benchmarks/knowledge-discovery.json",
    ],
}


class PhaseResult:
    def __init__(self, name, passed, details=None):
        self.name = name
        self.passed = passed
        self.details = details or []

    def to_dict(self):
        return {
            "name": self.name,
            "status": "PASS" if self.passed else "FAIL",
            "details": self.details,
        }


def phase1_file_integrity():
    """Phase 1: File Integrity"""
    missing = []
    found = 0
    total = 0
    for category, paths in REQUIRED_FILES.items():
        for p in paths:
            total += 1
            full = PROJECT_ROOT / p
            if full.exists():
                found += 1
            else:
                missing.append(p)

    details = [f"{found}/{total} files present"]
    if missing:
        details.append(f"missing: {', '.join(missing)}")
    return PhaseResult("Phase 1 File Integrity", found == total, details)


def phase2_config_parseable():
    """Phase 2: Config Parseable"""
    config_path = HARNESS_DIR / "config" / "harness.json"
    details = []

    if not config_path.exists():
        return PhaseResult("Phase 2 Config Parseable", False, ["harness.json not found"])

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except json.JSONDecodeError as e:
        return PhaseResult("Phase 2 Config Parseable", False, [f"JSON parse error: {e}"])

    required_top = ["version", "project", "language_profiles", "quality_gates", "pipeline", "context", "agents", "autopilot"]
    missing_top = [k for k in required_top if k not in cfg]
    if missing_top:
        details.append(f"missing top-level keys: {', '.join(missing_top)}")

    qg = cfg.get("quality_gates", {})
    required_qg = ["security_scan_command", "consistency_check_command"]
    missing_qg = [k for k in required_qg if k not in qg]
    if missing_qg:
        details.append(f"missing quality_gates keys: {', '.join(missing_qg)}")

    lp = cfg.get("language_profiles", {})
    if not lp:
        details.append("missing language_profiles")
    else:
        for lang, profile in lp.items():
            required_profile = ["build_command", "test_command", "min_coverage"]
            missing_profile = [k for k in required_profile if k not in profile]
            if missing_profile:
                details.append(f"language_profiles.{lang} missing: {', '.join(missing_profile)}")

    pl = cfg.get("pipeline", {})
    if "required_gates" not in pl:
        details.append("missing pipeline.required_gates")

    ap = cfg.get("autopilot", {})
    required_ap = ["max_coder_retries", "max_verify_retries", "max_consecutive_fails"]
    missing_ap = [k for k in required_ap if k not in ap]
    if missing_ap:
        details.append(f"missing autopilot keys: {', '.join(missing_ap)}")

    passed = len(details) == 0
    if passed:
        details.append(f"version {cfg.get('version', '?')}, all required keys present")
    return PhaseResult("Phase 2 Config Parseable", passed, details)


def phase3_hooks_executable():
    """Phase 3: Hooks Executable"""
    details = []
    hook_paths = REQUIRED_FILES["hooks"]
    compile_fails = []

    for p in hook_paths:
        full = PROJECT_ROOT / p
        if not full.exists():
            compile_fails.append(f"{p}: not found")
            continue
        try:
            result = subprocess.run(
                [sys.executable, "-m", "py_compile", str(full)],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                compile_fails.append(f"{p}: compile error")
        except subprocess.TimeoutExpired:
            compile_fails.append(f"{p}: timeout")

    if compile_fails:
        details.extend(compile_fails)
        return PhaseResult("Phase 3 Hooks Executable", False, details)

    # security-scan exit 0
    sec_scan = PROJECT_ROOT / ".claude/hooks/security-scan.py"
    try:
        result = subprocess.run(
            [sys.executable, str(sec_scan)],
            capture_output=True, text=True, timeout=30, cwd=str(PROJECT_ROOT),
        )
        if result.returncode != 0:
            details.append(f"security-scan.py exit {result.returncode}")
    except subprocess.TimeoutExpired:
        details.append("security-scan.py timeout")

    # consistency-check can start and runs clean on harness code
    cc = PROJECT_ROOT / ".claude/hooks/consistency-check.py"
    try:
        result = subprocess.run(
            [sys.executable, str(cc)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30, cwd=str(PROJECT_ROOT),
        )
        if result.returncode != 0:
            stderr = result.stderr.strip()[:200]
            details.append(f"consistency-check.py exit {result.returncode}: {stderr}")
    except subprocess.TimeoutExpired:
        details.append("consistency-check.py timeout")

    # Helper scripts compile.
    for helper in [".claude/scripts/coverage_check.py", ".claude/scripts/clean_runtime_state.py"]:
        full = PROJECT_ROOT / helper
        if full.exists():
            result = subprocess.run(
                [sys.executable, "-m", "py_compile", str(full)],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                details.append(f"{helper}: compile error")

    # Verify run_command module imports and executes without relying on shell builtins.
    rc_path = PROJECT_ROOT / ".claude" / "scripts" / "run_command.py"
    if rc_path.exists():
        code = (
            "import sys\n"
            f"sys.path.insert(0, {str(rc_path.parent)!r})\n"
            "from run_command import run_command\n"
            "ok, out, err = run_command([sys.executable, '-c', 'print(\"ok\")'], timeout=5)\n"
            "assert ok, err or out\n"
        )
        try:
            result = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                details.append(f"run_command.py import/exec failed: {result.stderr.strip()[:200]}")
        except subprocess.TimeoutExpired:
            details.append("run_command.py test timeout")

    if details:
        return PhaseResult("Phase 3 Hooks Executable", False, details)

    details.append(f"{len(hook_paths)} hooks compiled, security-scan exit 0, consistency-check exit 0, run_command OK")
    return PhaseResult("Phase 3 Hooks Executable", True, details)


def phase4_cross_references():
    """Phase 4: Cross-References Consistent"""
    details = []
    config_path = HARNESS_DIR / "config" / "harness.json"

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    ctx = cfg.get("context", {})

    # L1 file
    l1 = ctx.get("L1_file", "")
    if l1 and not (PROJECT_ROOT / l1).exists():
        details.append(f"L1_file not found: {l1}")

    # L2 files
    for phase, path in ctx.get("L2_files", {}).items():
        if path and not (PROJECT_ROOT / path).exists():
            details.append(f"L2_files[{phase}] not found: {path}")

    # quality_gates script references
    qg = cfg.get("quality_gates", {})
    script_fields = ["security_scan_command", "diff_command", "smoke_test_command", "consistency_check_command"]
    for field in script_fields:
        cmd = qg.get(field, "")
        if cmd and cmd.startswith("python .claude/hooks/"):
            script = cmd.split(" ", 1)[1]
            if not (PROJECT_ROOT / script).exists():
                details.append(f"quality_gates.{field} script not found: {script}")

    # pipeline should not reference removed scripts
    pl_str = json.dumps(cfg.get("pipeline", {}))
    if "repomap_command" in pl_str:
        details.append("pipeline still references removed repomap_command")

    # settings.json hook references
    settings_path = PROJECT_ROOT / ".claude" / "settings.json"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = json.load(f)
        for event_name, hook_groups in settings.get("hooks", {}).items():
            if not isinstance(hook_groups, list):
                continue
            for group in hook_groups:
                for hook in group.get("hooks", []):
                    cmd = hook.get("command", "")
                    if "python" in cmd:
                        parts = cmd.split()
                        for part in parts:
                            if part.endswith(".py"):
                                if not (PROJECT_ROOT / part).exists():
                                    details.append(f"settings.json hook script not found: {part}")

    # data-model.md autopilot fields vs harness.json
    dm_path = PROJECT_ROOT / ".harness/wiki/data-model.md"
    if dm_path.exists():
        dm_text = dm_path.read_text(encoding="utf-8")
        ap = cfg.get("autopilot", {})
        for key in ["max_coder_retries", "max_consecutive_fails"]:
            val = ap.get(key)
            if val is not None and key not in dm_text:
                details.append(f"data-model.md missing autopilot field: {key}")

    passed = len(details) == 0
    if passed:
        details.append("all cross-references valid")
    return PhaseResult("Phase 4 Cross-References", passed, details)


def phase5_agent_consistency():
    """Phase 5: Agent Consistency"""
    details = []

    def read_agent(name):
        path = PROJECT_ROOT / ".claude/agents" / f"{name}.md"
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8")

    # reviewer disallowedTools
    reviewer = read_agent("harness-reviewer")
    if "disallowedTools" not in reviewer:
        details.append("harness-reviewer.md missing disallowedTools")
    else:
        if "Edit" not in reviewer:
            details.append("harness-reviewer.md disallowedTools missing Edit")
        if "Write" not in reviewer:
            details.append("harness-reviewer.md disallowedTools missing Write")

    # gatekeeper disallowedTools
    gatekeeper = read_agent("harness-gatekeeper")
    if "disallowedTools" not in gatekeeper:
        details.append("harness-gatekeeper.md missing disallowedTools")
    else:
        if "Edit" not in gatekeeper:
            details.append("harness-gatekeeper.md disallowedTools missing Edit")
        if "Write" not in gatekeeper:
            details.append("harness-gatekeeper.md disallowedTools missing Write")

    # coder failure-log tolerance
    coder = read_agent("harness-coder")
    if "failure-log" in coder and "not found" not in coder and "skip" not in coder.lower():
        details.append("harness-coder.md references failure-log without skip/fallback")

    # verifier: no retry
    verifier = read_agent("harness-verifier")
    if verifier and "does not retry" not in verifier.lower():
        details.append("harness-verifier.md should explicitly state no retry")

    # verifier: 8 stages (match bold headers like **Phase N:)
    stage_count = len(re.findall(r"\*\*Phase\s+\d+:", verifier))
    if verifier and stage_count != 0 and stage_count != 8:
        details.append(f"harness-verifier.md has {stage_count} stages, expected 8")

    # verifier: required/optional distinction
    if verifier and ("required" not in verifier.lower() and "optional" not in verifier.lower()):
        details.append("harness-verifier.md should distinguish required/optional gates")

    # autopilot: reads from harness.json
    autopilot = read_agent("harness-autopilot")
    if autopilot and "harness.json" not in autopilot:
        details.append("harness-autopilot.md should reference harness.json for config")

    # autopilot: supports parallel coding
    if autopilot and "parallel" not in autopilot.lower():
        details.append("harness-autopilot.md should support parallel coding for independent features")

    # shared-protocols referenced by at least 2 agents
    sp_refs = 0
    for name in ["harness-coder", "harness-verifier", "harness-autopilot", "harness-owner"]:
        content = read_agent(name)
        if content and "shared-protocols" in content:
            sp_refs += 1
    if sp_refs < 2:
        details.append(f"only {sp_refs} agent(s) reference shared-protocols (recommend >= 2)")

    passed = len(details) == 0
    if passed:
        details.append("all agent constraints consistent")
    return PhaseResult("Phase 5 Agent Consistency", passed, details)


def phase6_runtime_clean():
    """Phase 6: Runtime State Clean"""
    details = []

    # session-changes.txt
    sc = HARNESS_DIR / ".session-changes.txt"
    if sc.exists():
        content = sc.read_text(encoding="utf-8").strip()
        if content:
            details.append(f".session-changes.txt not empty ({len(content.splitlines())} lines)")

    # dirty-marker.json
    dm = HARNESS_DIR / ".dirty-marker.json"
    if dm.exists():
        try:
            marker = json.loads(dm.read_text(encoding="utf-8"))
            if marker.get("status") == "dirty":
                details.append(f".dirty-marker.json status=dirty")
        except json.JSONDecodeError:
            details.append(".dirty-marker.json not valid JSON")

    # progress.txt: no project residue
    pt = HARNESS_DIR / "progress.txt"
    if pt.exists():
        text = pt.read_text(encoding="utf-8")
        non_comment_lines = [l for l in text.splitlines() if not l.strip().startswith("#") and l.strip()]
        project_indicators = ["Project initialization complete", "Feature list", "=== Session"]
        for line in non_comment_lines:
            for indicator in project_indicators:
                if indicator in line:
                    details.append(f"progress.txt contains project residue: '{indicator}'")
                    break

    # changes/ directory exists
    ch = HARNESS_DIR / "changes"
    if not ch.exists():
        details.append(".harness/changes/ directory missing")

    passed = len(details) == 0
    if passed:
        details.append("runtime state clean")
    return PhaseResult("Phase 6 Runtime State", passed, details)


PHASES = [
    ("1", phase1_file_integrity),
    ("2", phase2_config_parseable),
    ("3", phase3_hooks_executable),
    ("4", phase4_cross_references),
    ("5", phase5_agent_consistency),
    ("6", phase6_runtime_clean),
]


def run_all(phases_to_run=None):
    results = []
    for num, func in PHASES:
        if phases_to_run and num not in phases_to_run:
            continue
        results.append(func())
    return results


def print_human(results):
    print("Harness Self-Test Report")
    print("=" * 40)
    failures = 0
    for r in results:
        icon = "PASS" if r.passed else "FAIL"
        detail_str = f" ({'; '.join(r.details)})" if r.details else ""
        print(f"  {r.name}: {icon}{detail_str}")
        if not r.passed:
            failures += 1
    print("=" * 40)
    if failures == 0:
        print("Overall: ALL PASS")
    else:
        print(f"Overall: {failures} FAILURE(S)")
    return failures


def print_json(results):
    output = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phases": [r.to_dict() for r in results],
        "overall": "PASS" if all(r.passed for r in results) else "FAIL",
        "failures": sum(1 for r in results if not r.passed),
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return output["failures"]


def main():
    parser = argparse.ArgumentParser(description="Harness Framework Self-Test")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--phase", type=str, help="Run specific phase(s), e.g. '1' or '1,3,6'")
    args = parser.parse_args()

    phases_to_run = None
    if args.phase:
        phases_to_run = set(args.phase.split(","))

    results = run_all(phases_to_run)

    if args.json:
        failures = print_json(results)
    else:
        failures = print_human(results)

    sys.exit(failures)


if __name__ == "__main__":
    main()
