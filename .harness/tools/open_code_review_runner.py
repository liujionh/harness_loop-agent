#!/usr/bin/env python3
"""Open Code Review Runner

调用阿里 Open Code Review CLI 工具，并标准化输出格式。

核心原则：
- 调用稳定：所有异常场景都能处理
- 输出稳定：无论成功失败都有 summary
- 失败可见：错误信息清晰可追踪

LLM 配置:
    OCR CLI 通过环境变量读取 LLM 端点(ANTHROPIC_BASE_URL / ANTHROPIC_API_KEY / ANTHROPIC_MODEL)。
    Runner 启动时会自动加载工作目录下的 .env 文件(若存在),无需额外包装脚本。

Usage:
    # 默认：审查当前工作区变更
    python .harness/tools/open_code_review_runner.py

    # 审查指定范围
    python .harness/tools/open_code_review_runner.py --from main --to HEAD

    # 审查单个提交
    python .harness/tools/open_code_review_runner.py --commit abc123

    # 自定义规则和超时
    python .harness/tools/open_code_review_runner.py --rule custom.json --timeout 600
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


# LLM 配置环境变量名(OCR CLI 读取这些)
LLM_ENV_VARS = ["ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"]


def load_env_file() -> None:
    """从工作目录的 .env 文件加载 LLM 配置到 os.environ(已存在的值不覆盖)。

    简单的 KEY=VALUE 解析器,无外部依赖。
    缺失时静默跳过——OCR CLI 自身会给出更具体的错误。
    """
    env_path = Path(".env")
    if not env_path.exists():
        return

    try:
        with open(env_path, encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)
    except OSError:
        # .env 读失败不阻断流程,让 OCR CLI 用自己的错误处理
        pass

    # OCR CLI 期待 ANTHROPIC_MODEL,若用户 .env 漏配则用默认值
    # (model 名不是敏感信息,可作为合理默认)
    os.environ.setdefault("ANTHROPIC_MODEL", "claude-opus-4-7")


def check_llm_config() -> bool:
    """检查 OCR CLI 必需的 LLM 环境变量是否已配置(用于早期失败提示)。

    OCR CLI 要求:ANTHROPIC_BASE_URL + ANTHROPIC_AUTH_TOKEN + ANTHROPIC_MODEL
    (参考:https://github.com/alibaba-opencodereview/open-code-review)
    """
    return bool(
        os.environ.get("ANTHROPIC_BASE_URL")
        and os.environ.get("ANTHROPIC_AUTH_TOKEN")
        and os.environ.get("ANTHROPIC_MODEL")
    )


# 支持的 OCR 输出字段（按优先级）
ISSUE_FIELDS = ["comments", "findings", "issues", "reviews", "results"]

# Severity 统一映射
SEVERITY_MAP = {
    "CRITICAL": "CRITICAL",
    "HIGH": "CRITICAL",      # 统一为 CRITICAL
    "MEDIUM": "HIGH",        # 统一为 HIGH
    "LOW": "MEDIUM",         # 统一为 MEDIUM
    "INFO": "LOW",           # 统一为 LOW
    "UNKNOWN": "UNKNOWN",
    "WARNING": "MEDIUM",     # 兼容 WARNING
    "ERROR": "HIGH",         # 兼容 ERROR
    "FATAL": "CRITICAL"      # 兼容 FATAL
}

# 默认配置
DEFAULT_TIMEOUT = 300  # 秒
DEFAULT_RULE_FILE = ".harness/rules/open_code_review_rule.json"
OUTPUT_DIR = Path(".harness/outputs")
RESULT_FILE = OUTPUT_DIR / "open_code_review_result.json"
SUMMARY_FILE = OUTPUT_DIR / "open_code_review_summary.json"


def is_git_repo() -> bool:
    """检查是否在 Git 仓库中"""
    git_dir = Path(".git")
    if git_dir.exists():
        return True

    try:
        result = subprocess.run(
            ["git", "rev-parse", "--git-head"],
            capture_output=True,
            timeout=2
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def get_ocr_command() -> str:
    """获取 OCR 可执行命令"""
    # Windows 上优先使用 node ocr.js
    npm_prefix = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "npm", "node_modules", "@alibaba-group", "open-code-review", "bin", "ocr.js")
    npm_prefix = os.path.abspath(npm_prefix)
    if os.path.exists(npm_prefix):
        return f"node \"{npm_prefix}\""

    # Linux/Mac 上尝试 'ocr' 命令
    try:
        if subprocess.run(["ocr", "--version"], capture_output=True, timeout=2, shell=True).returncode == 0:
            return "ocr"
    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        pass

    return "ocr"  # 默认


def check_ocr_cli() -> bool:
    """检查 OCR CLI 是否安装"""
    try:
        # 尝试获取完整命令
        ocr_cmd = get_ocr_command()

        # 提取第一个命令进行检测
        if " " in ocr_cmd:
            # Windows: "node \"C:\...\ocr.js\"" -> 检测文件存在
            parts = ocr_cmd.split('"')
            if len(parts) >= 2:
                node_cmd = parts[0]
                ocr_js = parts[1].strip('"')
                # 检查文件是否存在
                return Path(ocr_js).exists()
            else:
                return False
        else:
            # Linux/Mac: 直接检查命令
            return subprocess.run(
                [ocr_cmd, "--version"],
                capture_output=True,
                timeout=5,
                shell=True
            ).returncode == 0

    except (FileNotFoundError, subprocess.TimeoutExpired, Exception):
        return False


def check_rule_file(rule_file: str) -> bool:
    """检查规则文件是否存在"""
    return Path(rule_file).exists()


def build_ocr_command(
    from_ref: str = None,
    to_ref: str = None,
    commit: str = None,
    rule_file: str = DEFAULT_RULE_FILE,
    format_type: str = "json"
) -> List[str]:
    """构建 OCR CLI 命令"""

    # 获取 OCR 基础命令
    ocr_base = get_ocr_command()

    # 如果是包含空格的命令（如 "node C:\...\ocr.js"），需要拆分
    if " " in ocr_base:
        cmd_parts = ocr_base.split()
        cmd = cmd_parts + ["review"]
    else:
        cmd = [ocr_base, "review"]

    # 优先：单个提交
    if commit:
        cmd.extend(["--commit", commit])
    # 其次：范围审查
    elif from_ref and to_ref:
        cmd.extend(["--from", from_ref, "--to", to_ref])
    # 默认：审查工作区（不传范围参数）

    # 规则文件
    if rule_file and Path(rule_file).exists():
        cmd.extend(["--rule", rule_file])

    # 输出格式
    cmd.extend(["--format", format_type])

    return cmd


def run_ocr_command(cmd: List[str], timeout: int) -> subprocess.CompletedProcess:
    """运行 OCR CLI 命令"""
    try:
        start_time = time.time()

        # 如果命令是多部分（如 ["node", "C:\...\ocr.js", "review", ...]）
        # 使用 shell=True 来确保正确执行
        command_str = " ".join(cmd)

        result = subprocess.run(
            command_str,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
            shell=True
        )
        duration = time.time() - start_time
        result.duration = duration
        return result
    except subprocess.TimeoutExpired as e:
        # 创建超时结果
        result = subprocess.CompletedProcess(
            args=cmd,
            returncode=-1,
            stdout="",
            stderr=f"Command timed out after {timeout} seconds"
        )
        result.duration = timeout
        return result


def normalize_severity(severity: str) -> str:
    """统一 severity 为标准 5 级"""
    return SEVERITY_MAP.get(severity, "UNKNOWN")


def parse_ocr_output(stdout: str) -> Dict[str, Any]:
    """解析 OCR JSON 输出，支持多种格式"""
    try:
        ocr_data = json.loads(stdout)

        # 处理 list 输出
        if isinstance(ocr_data, list):
            return {"issues": ocr_data}

        # 处理 dict 输出
        if isinstance(ocr_data, dict):
            # 检查各个可能的字段
            for field in ISSUE_FIELDS:
                if field in ocr_data:
                    return {"issues": ocr_data[field], "raw": ocr_data}

        # 未找到标准字段，返回空
        return {"issues": [], "raw": ocr_data}

    except json.JSONDecodeError as e:
        return {"error": str(e), "issues": []}


def generate_summary(
    status: str,
    parse_ok: bool,
    returncode: int,
    duration_sec: float,
    total_issues: int,
    by_severity: Dict[str, int],
    files_with_issues: List[str],
    error: str = None,
    command: str = ""
) -> None:
    """生成标准摘要到 summary.json"""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary = {
        "tool": "open-code-review",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": status,
        "parse_ok": parse_ok,
        "returncode": returncode,
        "duration_sec": round(duration_sec, 2),
        "total_issues": total_issues,
        "by_severity": {
            "CRITICAL": by_severity.get("CRITICAL", 0),
            "HIGH": by_severity.get("HIGH", 0),
            "MEDIUM": by_severity.get("MEDIUM", 0),
            "LOW": by_severity.get("LOW", 0),
            "UNKNOWN": by_severity.get("UNKNOWN", 0)
        },
        "files_with_issues": sorted(files_with_issues),
        "result_file": str(RESULT_FILE),
        "error": error
    }

    if command:
        summary["command"] = command

    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"[OK] Summary: {SUMMARY_FILE}")


def save_raw_result(
    command: str,
    returncode: int,
    duration_sec: float,
    stdout: str,
    stderr: str
) -> None:
    """保存原始输出到 result.json"""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    raw_output = {
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "command": command,
        "returncode": returncode,
        "duration_sec": round(duration_sec, 2),
        "stdout": stdout,
        "stderr": stderr
    }

    with open(RESULT_FILE, "w", encoding="utf-8") as f:
        json.dump(raw_output, f, indent=2, ensure_ascii=False)

    print(f"[OK] Result: {RESULT_FILE}")


def main():
    parser = argparse.ArgumentParser(
        description="Open Code Review Runner - 调用 OCR CLI 并标准化输出"
    )
    parser.add_argument(
        "--from",
        dest="from_ref",
        help="起始引用"
    )
    parser.add_argument(
        "--to",
        dest="to_ref",
        help="结束引用"
    )
    parser.add_argument(
        "--commit",
        help="审查单个提交"
    )
    parser.add_argument(
        "--rule",
        default=DEFAULT_RULE_FILE,
        dest="rule_file",
        help="规则文件路径"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help="超时时间(秒)"
    )

    args = parser.parse_args()

    # 0. 加载 .env 文件中的 LLM 配置
    load_env_file()

    # 1. 检查 Git 仓库
    print("Checking Git repository...")
    if not is_git_repo():
        print("[ERROR] Not a Git repository")
        generate_summary(
            status="no_git",
            parse_ok=False,
            returncode=1,
            duration_sec=0,
            total_issues=0,
            by_severity={},
            files_with_issues=[],
            error="Not a Git repository"
        )
        sys.exit(1)
    print("[OK] Git repository found")

    # 2. 检查 OCR CLI
    print("[CHECK] Checking OCR CLI...")
    if not check_ocr_cli():
        print("[ERROR] OCR CLI not found")
        print("   Install with: npm install -g @alibaba-group/open-code-review")
        generate_summary(
            status="no_ocr",
            parse_ok=False,
            returncode=1,
            duration_sec=0,
            total_issues=0,
            by_severity={},
            files_with_issues=[],
            error="OCR CLI not found"
        )
        sys.exit(1)
    print("[OK] OCR CLI found")

    # 2a. 检查 LLM 配置
    if not check_llm_config():
        print("[WARN] LLM config incomplete — OCR CLI may fail")
        print("   Required: ANTHROPIC_BASE_URL + ANTHROPIC_AUTH_TOKEN + ANTHROPIC_MODEL")
        print("   Configure via .env file (see .env.example)")

    # 3. 检查规则文件
    print(f"[CHECK] Checking rule file: {args.rule_file}")
    if not check_rule_file(args.rule_file):
        print(f"[WARN] Rule file not found: {args.rule_file}")
        print("   Using OCR built-in rules")
        args.rule_file = ""

    # 4. 构建命令
    cmd = build_ocr_command(
        from_ref=args.from_ref,
        to_ref=args.to_ref,
        commit=args.commit,
        rule_file=args.rule_file
    )
    command_str = " ".join(cmd)

    print("\n" + "=" * 50)
    print("Running Open Code Review")
    print("=" * 50)
    print(f"Command: {command_str}")
    print()

    # 5. 运行 OCR
    try:
        result = run_ocr_command(cmd, args.timeout)
    except Exception as e:
        print(f"[ERROR] Error running OCR: {e}")
        generate_summary(
            status="error",
            parse_ok=False,
            returncode=-1,
            duration_sec=0,
            total_issues=0,
            by_severity={},
            files_with_issues=[],
            error=str(e),
            command=command_str
        )
        sys.exit(1)

    # 6. 保存原始输出
    save_raw_result(
        command=command_str,
        returncode=result.returncode,
        duration_sec=getattr(result, "duration", 0),
        stdout=result.stdout,
        stderr=result.stderr
    )

    # 7. 解析并生成摘要
    print("\n[CHECK] Parsing OCR output...")

    # 超时处理
    if result.returncode == -1 and "timeout" in result.stderr:
        print("⏱️ OCR command timed out")
        generate_summary(
            status="timeout",
            parse_ok=False,
            returncode=result.returncode,
            duration_sec=args.timeout,
            total_issues=0,
            by_severity={},
            files_with_issues=[],
            error=result.stderr,
            command=command_str
        )
        sys.exit(1)

    # 解析输出
    if result.stdout:
        parsed = parse_ocr_output(result.stdout)
        parse_ok = "error" not in parsed
        issues = parsed.get("issues", [])

        # 统计
        severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0}
        files_with_issues = set()

        for issue in issues:
            severity = normalize_severity(issue.get("severity", "UNKNOWN"))
            severity_counts[severity] += 1

            file_path = issue.get("file", "")
            if file_path:
                files_with_issues.add(file_path)

        print(f"[OK] Parsed {len(issues)} issues")

        # 确定状态
        if result.returncode == 0:
            status = "success"
            error = None
        else:
            status = "failed"
            error = result.stderr if result.stderr else "OCR command failed"

        generate_summary(
            status=status,
            parse_ok=parse_ok,
            returncode=result.returncode,
            duration_sec=getattr(result, "duration", 0),
            total_issues=len(issues),
            by_severity=severity_counts,
            files_with_issues=sorted(files_with_issues),
            error=error,
            command=command_str
        )

    else:
        print("[WARN] No stdout from OCR")
        generate_summary(
            status="no_output",
            parse_ok=False,
            returncode=result.returncode,
            duration_sec=getattr(result, "duration", 0),
            total_issues=0,
            by_severity={},
            files_with_issues=[],
            error="No stdout from OCR",
            command=command_str
        )

    # 8. 最终状态
    print("\n" + "=" * 50)
    if result.returncode == 0:
        print("[OK] Open Code Review completed successfully")
    else:
        print(f"[WARN] Open Code Review completed with code {result.returncode}")
    print("=" * 50)

    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
