#!/usr/bin/env python3
"""Open Code Review Runner

调用阿里 Open Code Review CLI 工具，并标准化输出格式。

Usage:
    python .harness/tools/open_code_review_runner.py \\
        --from main \\
        --to HEAD \\
        --rule .harness/rules/open_code_review_rule.json
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def check_ocr_cli() -> bool:
    """检查 OCR CLI 是否安装"""
    try:
        result = subprocess.run(
            ["ocr", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def run_ocr_command(
    from_ref: str,
    to_ref: str,
    rule_file: str,
    format_type: str = "json"
) -> subprocess.CompletedProcess:
    """运行 OCR CLI 命令"""
    cmd = [
        "ocr",
        "review",
        "--from", from_ref,
        "--to", to_ref,
        "--rule", rule_file,
        "--format", format_type
    ]

    print(f"🔍 Running: {' '.join(cmd)}")

    start_time = time.time()
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8"
    )
    duration = time.time() - start_time

    # 添加 duration 到 result 对象
    result.duration = duration
    return result


def save_raw_output(
    result: subprocess.CompletedProcess,
    command: str,
    output_path: Path
) -> None:
    """保存原始输出到 result.json"""
    output_dir = output_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_output = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "command": command,
        "returncode": result.returncode,
        "duration": round(getattr(result, "duration", 0), 2),
        "stdout": result.stdout,
        "stderr": result.stderr
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(raw_output, f, indent=2, ensure_ascii=False)

    print(f"✅ Raw output saved to: {output_path}")


def parse_ocr_output(stdout: str) -> Dict[str, Any]:
    """解析 OCR JSON 输出"""
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as e:
        print(f"⚠️ Failed to parse OCR JSON output: {e}")
        return {
            "comments": [],
            "error": str(e)
        }


def generate_summary(
    ocr_data: Dict[str, Any],
    output_path: Path
) -> None:
    """生成标准摘要到 summary.json"""
    output_dir = output_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    comments = ocr_data.get("comments", [])
    findings = ocr_data.get("findings", [])

    # 兼容两种结构
    issues = comments if comments else findings

    # 统计严重级别
    severity_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
    files_with_issues = set()
    rules_triggered = set()

    for issue in issues:
        severity = issue.get("severity", "INFO").upper()
        if severity in severity_counts:
            severity_counts[severity] += 1

        file_path = issue.get("file", "")
        if file_path:
            files_with_issues.add(file_path)

        rule_name = issue.get("rule_name", issue.get("rule", ""))
        if rule_name:
            rules_triggered.add(rule_name)

    summary = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "total_issues": len(issues),
        "by_severity": severity_counts,
        "files_with_issues": sorted(list(files_with_issues)),
        "rules_triggered": sorted(list(rules_triggered)),
        "has_critical": severity_counts.get("HIGH", 0) > 0
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"✅ Summary saved to: {output_path}")
    print(f"   Total issues: {summary['total_issues']}")
    print(f"   HIGH: {severity_counts['HIGH']}, MEDIUM: {severity_counts['MEDIUM']}, LOW: {severity_counts['LOW']}")


def main():
    parser = argparse.ArgumentParser(
        description="Open Code Review Runner - 调用 OCR CLI 并标准化输出"
    )
    parser.add_argument(
        "--from",
        default="main",
        dest="from_ref",
        help="起始引用 (默认: main)"
    )
    parser.add_argument(
        "--to",
        default="HEAD",
        dest="to_ref",
        help="结束引用 (默认: HEAD)"
    )
    parser.add_argument(
        "--rule",
        default=".harness/rules/open_code_review_rule.json",
        dest="rule_file",
        help="规则文件路径"
    )
    parser.add_argument(
        "--format",
        default="json",
        dest="format_type",
        help="输出格式 (默认: json)"
    )
    parser.add_argument(
        "--output-dir",
        default=".harness/outputs",
        dest="output_dir",
        help="输出目录"
    )

    args = parser.parse_args()

    # 检查 OCR CLI
    print("🔍 Checking OCR CLI...")
    if not check_ocr_cli():
        print("❌ OCR CLI not found!")
        print("   Install with: npm install -g @alibaba-group/open-code-review")
        sys.exit(1)
    print("✅ OCR CLI found")

    # 检查规则文件
    rule_path = Path(args.rule_file)
    if not rule_path.exists():
        print(f"⚠️ Rule file not found: {rule_path}")
        print("   Using default rules (OCR built-in)")
        args.rule_file = ""  # 让 OCR 使用内置规则

    # 构建输出路径
    output_dir = Path(args.output_dir)
    result_path = output_dir / "open_code_review_result.json"
    summary_path = output_dir / "open_code_review_summary.json"

    # 运行 OCR
    print("\n" + "=" * 50)
    print("Running Open Code Review")
    print("=" * 50 + "\n")

    try:
        result = run_ocr_command(
            args.from_ref,
            args.to_ref,
            args.rule_file,
            args.format_type
        )
    except subprocess.TimeoutExpired:
        print("❌ OCR CLI timed out")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error running OCR CLI: {e}")
        sys.exit(1)

    # 保存原始输出
    command_str = f"ocr review --from {args.from_ref} --to {args.to_ref} --rule {args.rule_file} --format {args.format_type}"
    save_raw_output(result, command_str, result_path)

    # 解析并生成摘要
    if result.returncode == 0 and result.stdout:
        print("\n📊 Parsing OCR output...")
        ocr_data = parse_ocr_output(result.stdout)
        generate_summary(ocr_data, summary_path)
    else:
        print(f"\n⚠️ OCR CLI failed with returncode {result.returncode}")
        if result.stderr:
            print(f"   Error: {result.stderr}")

        # 生成失败的摘要
        summary = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "total_issues": 0,
            "error": "OCR CLI failed",
            "returncode": result.returncode,
            "stderr": result.stderr
        }
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

    print("\n" + "=" * 50)
    if result.returncode == 0:
        print("✅ Open Code Review completed successfully")
    else:
        print("⚠️ Open Code Review completed with errors")
    print("=" * 50)

    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
