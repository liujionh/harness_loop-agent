#!/usr/bin/env python3
"""
harness-self-test.py — Harness 框架完整性的机械化自检

6 阶段验证:文件完整性、配置解析、钩子编译、交叉引用、Agent 一致性、运行时状态。

用法:
  python .claude/scripts/harness-self-test.py          # 人类可读输出
  python .claude/scripts/harness-self-test.py --json   # 机器可读 JSON
  python .claude/scripts/harness-self-test.py --phase 3  # 仅运行指定阶段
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
    """阶段 1:文件完整性"""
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

    details = [f"{found}/{total} 个文件存在"]
    if missing:
        details.append(f"缺失: {', '.join(missing)}")
    return PhaseResult("Phase 1 File Integrity", found == total, details)


def phase2_config_parseable():
    """阶段 2:配置可解析"""
    config_path = HARNESS_DIR / "config" / "harness.json"
    details = []

    if not config_path.exists():
        return PhaseResult("Phase 2 Config Parseable", False, ["未找到 harness.json"])

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except json.JSONDecodeError as e:
        return PhaseResult("Phase 2 Config Parseable", False, [f"JSON 解析错误: {e}"])

    required_top = ["version", "project", "language_profiles", "quality_gates", "pipeline", "context", "agents", "autopilot"]
    missing_top = [k for k in required_top if k not in cfg]
    if missing_top:
        details.append(f"缺失顶层键: {', '.join(missing_top)}")

    qg = cfg.get("quality_gates", {})
    required_qg = ["security_scan_command", "consistency_check_command"]
    missing_qg = [k for k in required_qg if k not in qg]
    if missing_qg:
        details.append(f"缺失 quality_gates 键: {', '.join(missing_qg)}")

    lp = cfg.get("language_profiles", {})
    if not lp:
        details.append("缺失 language_profiles")
    else:
        for lang, profile in lp.items():
            required_profile = ["build_command", "test_command", "min_coverage"]
            missing_profile = [k for k in required_profile if k not in profile]
            if missing_profile:
                details.append(f"language_profiles.{lang} 缺失: {', '.join(missing_profile)}")

    pl = cfg.get("pipeline", {})
    if "required_gates" not in pl:
        details.append("缺失 pipeline.required_gates")

    ap = cfg.get("autopilot", {})
    required_ap = ["max_coder_retries", "max_verify_retries", "max_consecutive_fails"]
    missing_ap = [k for k in required_ap if k not in ap]
    if missing_ap:
        details.append(f"缺失 autopilot 键: {', '.join(missing_ap)}")

    passed = len(details) == 0
    if passed:
        details.append(f"版本 {cfg.get('version', '?')},所有必需键均存在")
    return PhaseResult("Phase 2 Config Parseable", passed, details)


def phase3_hooks_executable():
    """阶段 3:钩子可执行"""
    details = []
    hook_paths = REQUIRED_FILES["hooks"]
    compile_fails = []

    for p in hook_paths:
        full = PROJECT_ROOT / p
        if not full.exists():
            compile_fails.append(f"{p}: 未找到")
            continue
        try:
            result = subprocess.run(
                [sys.executable, "-m", "py_compile", str(full)],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                compile_fails.append(f"{p}: 编译错误")
        except subprocess.TimeoutExpired:
            compile_fails.append(f"{p}: 超时")

    if compile_fails:
        details.extend(compile_fails)
        return PhaseResult("Phase 3 Hooks Executable", False, details)

    # security-scan 退出码为 0
    sec_scan = PROJECT_ROOT / ".claude/hooks/security-scan.py"
    try:
        result = subprocess.run(
            [sys.executable, str(sec_scan)],
            capture_output=True, text=True, timeout=30, cwd=str(PROJECT_ROOT),
        )
        if result.returncode != 0:
            details.append(f"security-scan.py 退出码 {result.returncode}")
    except subprocess.TimeoutExpired:
        details.append("security-scan.py 超时")

    # consistency-check 可启动,且对 harness 代码运行无报错
    cc = PROJECT_ROOT / ".claude/hooks/consistency-check.py"
    try:
        result = subprocess.run(
            [sys.executable, str(cc)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30, cwd=str(PROJECT_ROOT),
        )
        if result.returncode != 0:
            stderr = result.stderr.strip()[:200]
            details.append(f"consistency-check.py 退出码 {result.returncode}: {stderr}")
    except subprocess.TimeoutExpired:
        details.append("consistency-check.py 超时")

    # 辅助脚本可编译。
    for helper in [".claude/scripts/coverage_check.py", ".claude/scripts/clean_runtime_state.py"]:
        full = PROJECT_ROOT / helper
        if full.exists():
            result = subprocess.run(
                [sys.executable, "-m", "py_compile", str(full)],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                details.append(f"{helper}: 编译错误")

    # 验证 run_command 模块可导入并执行,且不依赖 shell 内建命令。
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
                details.append(f"run_command.py 导入/执行失败: {result.stderr.strip()[:200]}")
        except subprocess.TimeoutExpired:
            details.append("run_command.py 测试超时")

    if details:
        return PhaseResult("Phase 3 Hooks Executable", False, details)

    details.append(f"{len(hook_paths)} 个钩子编译通过,security-scan 退出码 0,consistency-check 退出码 0,run_command OK")
    return PhaseResult("Phase 3 Hooks Executable", True, details)


def phase4_cross_references():
    """阶段 4:交叉引用一致"""
    details = []
    config_path = HARNESS_DIR / "config" / "harness.json"

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    ctx = cfg.get("context", {})

    # L1 文件
    l1 = ctx.get("L1_file", "")
    if l1 and not (PROJECT_ROOT / l1).exists():
        details.append(f"未找到 L1_file: {l1}")

    # L2 文件
    for phase, path in ctx.get("L2_files", {}).items():
        if path and not (PROJECT_ROOT / path).exists():
            details.append(f"未找到 L2_files[{phase}]: {path}")

    # quality_gates 脚本引用
    qg = cfg.get("quality_gates", {})
    script_fields = ["security_scan_command", "diff_command", "smoke_test_command", "consistency_check_command"]
    for field in script_fields:
        cmd = qg.get(field, "")
        if cmd and cmd.startswith("python .claude/hooks/"):
            script = cmd.split(" ", 1)[1]
            if not (PROJECT_ROOT / script).exists():
                details.append(f"未找到 quality_gates.{field} 脚本: {script}")

    # pipeline 不应引用已移除的脚本
    pl_str = json.dumps(cfg.get("pipeline", {}))
    if "repomap_command" in pl_str:
        details.append("pipeline 仍引用了已移除的 repomap_command")

    # settings.json 钩子引用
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
                                    details.append(f"未找到 settings.json 钩子脚本: {part}")

    # data-model.md 的 autopilot 字段与 harness.json 对比
    dm_path = PROJECT_ROOT / ".harness/wiki/data-model.md"
    if dm_path.exists():
        dm_text = dm_path.read_text(encoding="utf-8")
        ap = cfg.get("autopilot", {})
        for key in ["max_coder_retries", "max_consecutive_fails"]:
            val = ap.get(key)
            if val is not None and key not in dm_text:
                details.append(f"data-model.md 缺失 autopilot 字段: {key}")

    passed = len(details) == 0
    if passed:
        details.append("所有交叉引用均有效")
    return PhaseResult("Phase 4 Cross-References", passed, details)


def phase5_agent_consistency():
    """阶段 5:Agent 一致性"""
    details = []

    def read_agent(name):
        path = PROJECT_ROOT / ".claude/agents" / f"{name}.md"
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8")

    # 评审器 disallowedTools
    reviewer = read_agent("harness-reviewer")
    if "disallowedTools" not in reviewer:
        details.append("harness-reviewer.md 缺失 disallowedTools")
    else:
        if "Edit" not in reviewer:
            details.append("harness-reviewer.md 的 disallowedTools 缺失 Edit")
        if "Write" not in reviewer:
            details.append("harness-reviewer.md 的 disallowedTools 缺失 Write")

    # 守门器 disallowedTools
    gatekeeper = read_agent("harness-gatekeeper")
    if "disallowedTools" not in gatekeeper:
        details.append("harness-gatekeeper.md 缺失 disallowedTools")
    else:
        if "Edit" not in gatekeeper:
            details.append("harness-gatekeeper.md 的 disallowedTools 缺失 Edit")
        if "Write" not in gatekeeper:
            details.append("harness-gatekeeper.md 的 disallowedTools 缺失 Write")

    # 编码器对 failure-log 的容错
    coder = read_agent("harness-coder")
    if "failure-log" in coder and "not found" not in coder and "skip" not in coder.lower():
        details.append("harness-coder.md 引用了 failure-log 但缺少 skip/回退处理")

    # 验证器:不重试
    verifier = read_agent("harness-verifier")
    if verifier and "does not retry" not in verifier.lower():
        details.append("harness-verifier.md 应明确声明不重试")

    # 验证器:8 个阶段(匹配 **Phase N: 这样的粗体标题)
    stage_count = len(re.findall(r"\*\*Phase\s+\d+:", verifier))
    if verifier and stage_count != 0 and stage_count != 8:
        details.append(f"harness-verifier.md 有 {stage_count} 个阶段,期望 8 个")

    # 验证器:必选/可选的区分
    if verifier and ("required" not in verifier.lower() and "optional" not in verifier.lower()):
        details.append("harness-verifier.md 应区分必选/可选质量门禁")

    # autopilot:从 harness.json 读取
    autopilot = read_agent("harness-autopilot")
    if autopilot and "harness.json" not in autopilot:
        details.append("harness-autopilot.md 应引用 harness.json 作为配置来源")

    # autopilot:支持并行编码
    if autopilot and "parallel" not in autopilot.lower():
        details.append("harness-autopilot.md 应支持对独立功能进行并行编码")

    # shared-protocols 至少被 2 个 agent 引用
    sp_refs = 0
    for name in ["harness-coder", "harness-verifier", "harness-autopilot", "harness-owner"]:
        content = read_agent(name)
        if content and "shared-protocols" in content:
            sp_refs += 1
    if sp_refs < 2:
        details.append(f"仅有 {sp_refs} 个 agent 引用了 shared-protocols(建议 >= 2)")

    passed = len(details) == 0
    if passed:
        details.append("所有 agent 约束一致")
    return PhaseResult("Phase 5 Agent Consistency", passed, details)


def phase6_runtime_clean():
    """阶段 6:运行时状态干净"""
    details = []

    # session-changes.txt
    sc = HARNESS_DIR / ".session-changes.txt"
    if sc.exists():
        content = sc.read_text(encoding="utf-8").strip()
        if content:
            details.append(f".session-changes.txt 非空({len(content.splitlines())} 行)")

    # dirty-marker.json
    dm = HARNESS_DIR / ".dirty-marker.json"
    if dm.exists():
        try:
            marker = json.loads(dm.read_text(encoding="utf-8"))
            if marker.get("status") == "dirty":
                details.append(f".dirty-marker.json status=dirty")
        except json.JSONDecodeError:
            details.append(".dirty-marker.json 不是有效 JSON")

    # progress.txt:无项目残留
    pt = HARNESS_DIR / "progress.txt"
    if pt.exists():
        text = pt.read_text(encoding="utf-8")
        non_comment_lines = [l for l in text.splitlines() if not l.strip().startswith("#") and l.strip()]
        project_indicators = ["Project initialization complete", "Feature list", "=== Session"]
        for line in non_comment_lines:
            for indicator in project_indicators:
                if indicator in line:
                    details.append(f"progress.txt 包含项目残留: '{indicator}'")
                    break

    # changes/ 目录是否存在
    ch = HARNESS_DIR / "changes"
    if not ch.exists():
        details.append(".harness/changes/ 目录缺失")

    passed = len(details) == 0
    if passed:
        details.append("运行时状态干净")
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
    print("Harness 自检报告")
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
        print("总体:全部通过")
    else:
        print(f"总体:{failures} 项失败")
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
    parser = argparse.ArgumentParser(description="Harness 框架自检")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出")
    parser.add_argument("--phase", type=str, help="运行指定阶段,例如 '1' 或 '1,3,6'")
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
