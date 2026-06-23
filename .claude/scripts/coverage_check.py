#!/usr/bin/env python3
"""用于 Harness 质量门禁的机械化覆盖率阈值检查。

测试命令负责运行测试套件。本辅助工具仅检查是否存在覆盖率证据,
并确认其满足配置的阈值。支持来自 Jest/Istanbul、Cobertura/coverage.py、
lcov 以及 Go coverprofile 的常见产物。
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def _pct(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_istanbul_summary(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, f"{path}: 无法解析 JSON ({exc})"

    total = data.get("total", {})
    values = []
    for metric in ("lines", "statements", "functions", "branches"):
        metric_pct = _pct(total.get(metric, {}).get("pct"))
        if metric_pct is not None:
            values.append((metric, metric_pct))

    if not values:
        return None, f"{path}: 无总体覆盖率指标"
    return values, None


def _parse_cobertura_xml(path: Path):
    try:
        root = ET.parse(path).getroot()
    except Exception as exc:
        return None, f"{path}: 无法解析 XML ({exc})"

    values = []
    line_rate = _pct(root.attrib.get("line-rate"))
    branch_rate = _pct(root.attrib.get("branch-rate"))
    if line_rate is not None:
        values.append(("lines", line_rate * 100))
    if branch_rate is not None:
        values.append(("branches", branch_rate * 100))

    if not values:
        return None, f"{path}: 无 line-rate/branch-rate 指标"
    return values, None


def _parse_lcov(path: Path):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return None, f"{path}: 无法读取 ({exc})"

    lines_found = 0
    lines_hit = 0
    for line in text.splitlines():
        if line.startswith("LF:"):
            lines_found += int(line[3:] or "0")
        elif line.startswith("LH:"):
            lines_hit += int(line[3:] or "0")

    if lines_found <= 0:
        return None, f"{path}: 无 LF/LH 指标"
    return [("lines", 100.0 * lines_hit / lines_found)], None


def _parse_go_coverprofile(path: Path):
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as exc:
        return None, f"{path}: 无法读取 ({exc})"

    total_statements = 0
    covered_statements = 0
    for line in lines:
        line = line.strip()
        if not line or line.startswith("mode:"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        try:
            statements = int(parts[-2])
            count = int(parts[-1])
        except ValueError:
            continue
        total_statements += statements
        if count > 0:
            covered_statements += statements

    if total_statements <= 0:
        return None, f"{path}: 无 coverprofile 块"
    return [("statements", 100.0 * covered_statements / total_statements)], None


def _command_enforces_threshold(command: str, min_coverage: float) -> tuple[bool, str]:
    """当测试命令本身强制了相同阈值时返回 True。"""
    patterns = [
        r"--cov-fail-under(?:=|\s+)(\d+(?:\.\d+)?)",
        r"--coverage-fail-under(?:=|\s+)(\d+(?:\.\d+)?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, command)
        if match and float(match.group(1)) >= min_coverage:
            return True, f"测试命令强制覆盖率 >= {match.group(1)}"
    return False, ""


def _candidate_reports(project_root: Path):
    candidates = [
        ("istanbul", project_root / "coverage" / "coverage-summary.json"),
        ("istanbul", project_root / "web" / "coverage" / "coverage-summary.json"),
        ("istanbul", project_root / "backend" / "coverage" / "coverage-summary.json"),
        ("cobertura", project_root / "coverage.xml"),
        ("cobertura", project_root / "backend" / "coverage.xml"),
        ("lcov", project_root / "coverage" / "lcov.info"),
        ("lcov", project_root / "web" / "coverage" / "lcov.info"),
        ("go", project_root / "coverage.out"),
    ]
    return [(kind, path) for kind, path in candidates if path.is_file()]


def check_coverage(project_root: Path, min_coverage: float, test_command: str = ""):
    parsers = {
        "istanbul": _parse_istanbul_summary,
        "cobertura": _parse_cobertura_xml,
        "lcov": _parse_lcov,
        "go": _parse_go_coverprofile,
    }

    failures = []
    checked = []
    for kind, path in _candidate_reports(project_root):
        values, error = parsers[kind](path)
        if error:
            failures.append(error)
            continue
        assert values is not None
        checked.append((path, values))
        low = [(name, value) for name, value in values if value < min_coverage]
        if low:
            detail = ", ".join(f"{name}={value:.1f}%" for name, value in low)
            failures.append(f"{path}: 低于 {min_coverage:.1f}% ({detail})")

    if checked:
        if failures:
            return False, failures
        summaries = []
        for path, values in checked:
            metric_text = ", ".join(f"{name}={value:.1f}%" for name, value in values)
            summaries.append(f"{path}: {metric_text}")
        return True, summaries

    enforced, reason = _command_enforces_threshold(test_command, min_coverage)
    if enforced:
        return True, [reason]

    return False, [
        "未找到覆盖率产物;预期 coverage-summary.json、coverage.xml、"
        "lcov.info 或 coverage.out"
    ]


def main():
    parser = argparse.ArgumentParser(description="检查覆盖率阈值")
    parser.add_argument("--project-root", default=os.getcwd())
    parser.add_argument("--min", type=float, required=True, dest="min_coverage")
    parser.add_argument("--test-command", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    ok, details = check_coverage(Path(args.project_root), args.min_coverage, args.test_command)

    if args.json:
        print(json.dumps({"ok": ok, "details": details}, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if ok else "FAIL"
        print(f"coverage-check: {status}")
        for detail in details:
            print(f"  {detail}")

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
