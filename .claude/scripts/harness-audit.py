#!/usr/bin/env python3
"""
harness-audit.py — Harness 框架 7 维度审计

从 self-test.py 扩展而来,实现确定性的 7 维度评分:
1. 工具覆盖度(Tool Coverage)
2. 上下文效率(Context Efficiency)
3. 质量门禁(Quality Gates)
4. 记忆持久化(Memory Persistence)
5. 评估覆盖度(Eval Coverage)
6. 安全护栏(Security Guardrails)
7. 成本效率(Cost Efficiency)

用法:
  python .claude/scripts/harness-audit.py           # 人类可读输出
  python .claude/scripts/harness-audit.py --json     # 机器可读 JSON
"""
import sys
import os
import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS_DIR = PROJECT_ROOT / ".harness"
CONFIG_PATH = HARNESS_DIR / "config" / "harness.json"


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


# ─── 维度 1:工具覆盖度 Tool Coverage(0-10) ───

def score_tool_coverage(cfg):
    score = 10
    findings = []

    # Agent 文件完整性
    agents = [
        "harness-owner", "harness-initializer", "harness-coder",
        "harness-reviewer", "harness-verifier", "harness-gatekeeper",
        "harness-autopilot",
    ]
    missing_agents = []
    for a in agents:
        p = PROJECT_ROOT / ".claude/agents" / f"{a}.md"
        if not p.exists():
            missing_agents.append(a)
    if missing_agents:
        score -= 2
        findings.append(f"缺失 agents: {', '.join(missing_agents)}")

    # 命令文件完整性
    cmds = [
        "harness-init", "harness-analyze", "harness-code", "harness-review",
        "harness-verify", "harness-status", "harness-save", "harness-resume",
        "harness-autopilot", "harness-self-test",
    ]
    missing_cmds = []
    for c in cmds:
        p = PROJECT_ROOT / ".claude/commands" / f"{c}.md"
        if not p.exists():
            missing_cmds.append(c)
    if missing_cmds:
        score -= 1
        findings.append(f"缺失 commands: {', '.join(missing_cmds)}")

    # 钩子脚本完整性
    hooks = [
        "on-stop.py", "on-file-change.py", "validate-feature-write.py",
        "create-change-dir.py", "generate-summary.py", "append-changelog.py",
        "diff-stat.py", "security-scan.py", "smoke-test.py", "consistency-check.py",
    ]
    missing_hooks = []
    for h in hooks:
        p = PROJECT_ROOT / ".claude/hooks" / h
        if not p.exists():
            missing_hooks.append(h)
    if missing_hooks:
        score -= 1
        findings.append(f"缺失 hooks: {', '.join(missing_hooks)}")

    # 工具脚本
    scripts = ["harness-self-test.py", "trajectory.py", "harness-audit.py"]
    for s in scripts:
        if not (PROJECT_ROOT / ".claude/scripts" / s).exists():
            score -= 0.5
            findings.append(f"缺失 script: {s}")

    # settings.json 钩子注册
    settings_path = PROJECT_ROOT / ".claude/settings.json"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = json.load(f)
        hook_events = set(settings.get("hooks", {}).keys())
        expected = {"Stop", "PostToolUse", "PreToolUse"}
        missing_events = expected - hook_events
        if missing_events:
            score -= 0.5
            findings.append(f"settings.json 缺失钩子事件: {', '.join(missing_events)}")

    return max(0, min(10, score)), findings


# ─── 维度 2:上下文效率 Context Efficiency(0-10) ───

def score_context_efficiency(cfg):
    score = 10
    findings = []

    # L1/L2/L3 文件是否存在
    l1 = cfg.get("context", {}).get("L1_file", "")
    if l1 and not (PROJECT_ROOT / l1).exists():
        score -= 2
        findings.append(f"L1 文件缺失: {l1}")

    for phase, path in cfg.get("context", {}).get("L2_files", {}).items():
        if path and not (PROJECT_ROOT / path).exists():
            score -= 1
            findings.append(f"L2 文件缺失: {path}")

    l3_dir = cfg.get("context", {}).get("L3_dir", "")
    if l3_dir:
        l3_path = PROJECT_ROOT / l3_dir
        if not l3_path.exists():
            score -= 1
            findings.append(f"L3 目录缺失: {l3_dir}")
        else:
            l3_files = list(l3_path.glob("*.md"))
            if len(l3_files) < 2:
                score -= 1
                findings.append(f"L3 目录仅有 {len(l3_files)} 个文件(期望 >= 2)")

    # shared_dependencies 引用(由初始化器在运行时生成,缺失不扣分)
    sd = cfg.get("context", {}).get("shared_dependencies", "")
    if sd and not (PROJECT_ROOT / sd).exists():
        findings.append(f"shared_dependencies 尚未生成: {sd}(首次运行前正常)")

    # Agent 文件大小(过长 = 上下文效率差)
    agent_dir = PROJECT_ROOT / ".claude/agents"
    for agent_file in agent_dir.glob("harness-*.md"):
        lines = len(agent_file.read_text(encoding="utf-8").splitlines())
        if lines > 300:
            score -= 0.5
            findings.append(f"{agent_file.name}: {lines} 行(建议 < 300)")

    return max(0, min(10, score)), findings


# ─── 维度 3:质量门禁 Quality Gates(0-10) ───

def score_quality_gates(cfg):
    score = 10
    findings = []

    qg = cfg.get("quality_gates", {})
    framework_mode = qg.get("framework_mode", False)
    required_keys = [
        "build_command", "typecheck_command", "test_command",
        "min_coverage", "security_scan_command", "consistency_check_command",
    ]
    for k in required_keys:
        if k not in qg:
            score -= 1
            findings.append(f"缺失 quality_gates.{k}")

    # validate-feature-write.py 存在且可导入
    vfw = PROJECT_ROOT / ".claude/hooks/validate-feature-write.py"
    if not vfw.exists():
        score -= 2
        findings.append("validate-feature-write.py 缺失(对不变量的机械化强制)")
    else:
        content = vfw.read_text(encoding="utf-8")
        if "ALLOWED_FEATURE_FIELDS" not in content:
            score -= 1
            findings.append("validate-feature-write.py 缺失 ALLOWED_FEATURE_FIELDS")

    # pipeline.required_gates 配置
    pl = cfg.get("pipeline", {})
    rg = pl.get("required_gates", [])
    if not rg:
        score -= 1
        findings.append("pipeline.required_gates 未配置")
    elif "consistency" not in rg:
        score -= 0.5
        findings.append("required_gates 中未包含 consistency")

    # min_coverage >= 80(框架自身模式豁免:无应用代码,无覆盖率要求)
    mc = qg.get("min_coverage", 0)
    if not framework_mode and mc < 80:
        score -= 1
        findings.append(f"min_coverage = {mc}(建议 >= 80)")
    elif framework_mode:
        findings.append(f"framework_mode=true(框架自身,min_coverage={mc} 豁免)")

    return max(0, min(10, score)), findings


# ─── 维度 4:记忆持久化 Memory Persistence(0-10) ───

def score_memory_persistence(cfg):
    score = 10
    findings = []

    # failure-log.jsonl 是否存在
    fl = HARNESS_DIR / "failure-log.jsonl"
    if not fl.exists():
        # 不扣分 - 首次使用时不存在属正常
        findings.append("failure-log.jsonl 尚未创建(首次运行时正常)")
    else:
        try:
            lines = fl.read_text(encoding="utf-8").strip().splitlines()
            if len(lines) > 50:
                score -= 0.5
                findings.append(f"failure-log.jsonl 有 {len(lines)} 条记录(建议归档)")
        except Exception:
            pass

    # progress.txt 是否存在
    pt = HARNESS_DIR / "progress.txt"
    if pt.exists():
        lines = [l for l in pt.read_text(encoding="utf-8").splitlines() if l.strip()]
        if len(lines) > 100:
            score -= 0.5
            findings.append(f"progress.txt 有 {len(lines)} 行(建议归档)")

    # trajectory.py 是否存在且功能完整
    traj = PROJECT_ROOT / ".claude/scripts/trajectory.py"
    if not traj.exists():
        score -= 2
        findings.append("trajectory.py 缺失")
    else:
        content = traj.read_text(encoding="utf-8")
        for func in ["def event(", "def summary(", "def meta("]:
            if func not in content:
                score -= 0.5
                findings.append(f"trajectory.py 缺失 {func}")

    # trajectories 目录是否存在
    td = HARNESS_DIR / "trajectories"
    if not td.exists():
        score -= 0.5
        findings.append(".harness/trajectories/ 目录缺失")

    # failure-log-manager.py 是否存在
    flm = PROJECT_ROOT / ".claude/scripts/failure-log-manager.py"
    if not flm.exists():
        score -= 1
        findings.append("failure-log-manager.py 缺失(无归档支持)")
    else:
        content = flm.read_text(encoding="utf-8")
        if "cmd_archive" not in content and "cmd_tail" not in content:
            score -= 0.5
            findings.append("failure-log-manager.py 缺失 archive/tail 函数")

    return max(0, min(10, score)), findings


# ─── 维度 5:评估覆盖度 Eval Coverage(0-10) ───

def score_eval_coverage(cfg):
    score = 10
    findings = []

    # self-test.py 是否存在并覆盖 6 个阶段
    st = PROJECT_ROOT / ".claude/scripts/harness-self-test.py"
    if not st.exists():
        score -= 3
        findings.append("harness-self-test.py 缺失")
    else:
        content = st.read_text(encoding="utf-8")
        expected_phases = ["phase1", "phase2", "phase3", "phase4", "phase5", "phase6"]
        for p in expected_phases:
            if f"def {p}_" not in content:
                score -= 0.5
                findings.append(f"self-test 缺失 {p}")

    # 基准测试文件
    bm_dir = HARNESS_DIR / "benchmarks"
    if not bm_dir.exists():
        score -= 2
        findings.append(".harness/benchmarks/ 目录缺失")
    else:
        bm_files = list(bm_dir.glob("*.json"))
        if len(bm_files) < 2:
            score -= 1
            findings.append(f"仅有 {len(bm_files)} 个基准测试文件(建议 >= 2)")

    # benchmark-runner.py
    br = PROJECT_ROOT / ".claude/scripts/benchmark-runner.py"
    if not br.exists():
        score -= 1
        findings.append("benchmark-runner.py 缺失")

    return max(0, min(10, score)), findings


# ─── 维度 6:安全护栏 Security Guardrails(0-10) ───

def score_security_guardrails(cfg):
    score = 10
    findings = []

    # security-scan.py 是否存在
    ss = PROJECT_ROOT / ".claude/hooks/security-scan.py"
    if not ss.exists():
        score -= 2
        findings.append("security-scan.py 缺失")
    else:
        content = ss.read_text(encoding="utf-8")
        if "security_patterns" not in content:
            score -= 1
            findings.append("security-scan.py 未从配置读取 security_patterns")

    # security_patterns 配置
    patterns = cfg.get("quality_gates", {}).get("security_patterns", [])
    if len(patterns) < 5:
        score -= 1
        findings.append(f"仅有 {len(patterns)} 个 security_patterns(建议 >= 5)")

    # 评审器 disallowedTools
    reviewer_path = PROJECT_ROOT / ".claude/agents/harness-reviewer.md"
    if reviewer_path.exists():
        content = reviewer_path.read_text(encoding="utf-8")
        if "disallowedTools" not in content:
            score -= 2
            findings.append("harness-reviewer 缺失 disallowedTools")
        elif "Edit" not in content or "Write" not in content:
            score -= 1
            findings.append("harness-reviewer 的 disallowedTools 不完整")

    # 守门器 disallowedTools
    gk_path = PROJECT_ROOT / ".claude/agents/harness-gatekeeper.md"
    if gk_path.exists():
        content = gk_path.read_text(encoding="utf-8")
        if "disallowedTools" not in content:
            score -= 1
            findings.append("harness-gatekeeper 缺失 disallowedTools")

    # security-hardening.md 规则
    sh = PROJECT_ROOT / ".claude/rules/security-hardening.md"
    if not sh.exists():
        score -= 1
        findings.append("security-hardening.md 规则缺失")

    # .gitignore 包含 .env
    gi = PROJECT_ROOT / ".gitignore"
    if gi.exists():
        content = gi.read_text(encoding="utf-8")
        if ".env" not in content:
            score -= 0.5
            findings.append(".gitignore 缺失 .env 排除项")
    else:
        score -= 0.5
        findings.append(".gitignore 缺失")

    return max(0, min(10, score)), findings


# ─── 维度 7:成本效率 Cost Efficiency(0-10) ───

def score_cost_efficiency(cfg):
    score = 10
    findings = []

    # 模型路由配置
    agents_cfg = cfg.get("agents", {})
    expected_agents = ["initializer_model", "coder_model", "reviewer_model", "verifier_model", "gatekeeper_model"]
    for a in expected_agents:
        if a not in agents_cfg:
            score -= 0.5
            findings.append(f"agents.{a} 未配置")

    # 编码器和验证器应使用 Sonnet(而非 Opus)
    if agents_cfg.get("coder_model") == "opus":
        score -= 0.5
        findings.append("coder_model=opus(出于成本考虑建议用 sonnet)")
    if agents_cfg.get("verifier_model") == "opus":
        score -= 0.5
        findings.append("verifier_model=opus(出于成本考虑建议用 sonnet)")

    # Autopilot 功能总数上限
    ap = cfg.get("autopilot", {})
    if ap.get("max_features", 0) > 20:
        score -= 0.5
        findings.append(f"max_features={ap.get('max_features')}(建议 <= 12)")

    # Autopilot 批次配置
    if "max_features_per_batch" not in ap:
        score -= 0.5
        findings.append("autopilot.max_features_per_batch 未配置")

    # 上下文预算规则
    cb = PROJECT_ROOT / ".claude/rules/context-budget.md"
    if not cb.exists():
        score -= 1
        findings.append("context-budget.md 规则缺失")

    # Autopilot 并行支持(检查 autopilot agent 是否提及并行编码)
    ap_agent = PROJECT_ROOT / ".claude/agents/harness-autopilot.md"
    if ap_agent.exists():
        content = ap_agent.read_text(encoding="utf-8")
        if "parallel" not in content.lower():
            score -= 1
            findings.append("autopilot agent 不支持对独立功能进行并行编码")

    return max(0, min(10, score)), findings


# ─── 主流程 ───

DIMENSIONS = [
    ("Tool Coverage", score_tool_coverage),
    ("Context Efficiency", score_context_efficiency),
    ("Quality Gates", score_quality_gates),
    ("Memory Persistence", score_memory_persistence),
    ("Eval Coverage", score_eval_coverage),
    ("Security Guardrails", score_security_guardrails),
    ("Cost Efficiency", score_cost_efficiency),
]


def run_audit():
    cfg = load_config()
    results = []
    for name, scorer in DIMENSIONS:
        score, findings = scorer(cfg)
        results.append({"name": name, "score": score, "findings": findings})
    return results


def print_human(results):
    total = sum(r["score"] for r in results)
    max_total = len(results) * 10

    print("Harness 审计 — 7 维度评分")
    print("=" * 50)
    for r in results:
        icon = "OK" if r["score"] >= 8 else ("!!" if r["score"] >= 5 else "XX")
        print(f"  {icon} {r['name']:12s}: {r['score']:5.1f}/10")
        for f in r["findings"]:
            print(f"     - {f}")
    print("=" * 50)
    print(f"  总分: {total}/{max_total}")

    # 改进建议前 3 项
    sorted_dims = sorted(results, key=lambda r: r["score"])
    print("\n改进建议前 3 项:")
    for i, r in enumerate(sorted_dims[:3], 1):
        print(f"  {i}. [{r['name']}] {r['findings'][0] if r['findings'] else '无'}")

    return total


def print_json(results):
    total = sum(r["score"] for r in results)
    max_total = len(results) * 10

    sorted_dims = sorted(results, key=lambda r: r["score"])
    top_actions = [
        {"dimension": r["name"], "action": r["findings"][0] if r["findings"] else "无"}
        for r in sorted_dims[:3]
    ]

    output = {
        "overall_score": total,
        "max_score": max_total,
        "dimensions": [
            {"name": r["name"], "score": r["score"], "max": 10, "findings": r["findings"]}
            for r in results
        ],
        "top_actions": top_actions,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return total


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Harness 框架 7 维度审计")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = parser.parse_args()

    results = run_audit()
    if args.json:
        print_json(results)
    else:
        print_human(results)


if __name__ == "__main__":
    main()
