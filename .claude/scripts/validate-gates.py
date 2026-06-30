#!/usr/bin/env python3
"""
validate-gates.py — 质量门禁依赖检查脚本

检查 harness.json 中配置的所有质量门禁命令是否存在且可执行。
支持必需门禁(required)和可选门禁(optional)的区分。

用法:
  python .claude/scripts/validate-gates.py                    # 人类可读输出
  python .claude/scripts/validate-gates.py --json             # 机器可读 JSON
  python .claude/scripts/validate-gates.py --required-only    # 仅检查必需门禁
"""
import sys
import os
import json
import argparse
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HARNESS_CONFIG = PROJECT_ROOT / ".harness" / "config" / "harness.json"


class ValidationResult:
    """单个门禁的验证结果"""
    def __init__(self, gate_name: str, required: bool, valid: bool, reason: str = ""):
        self.gate_name = gate_name
        self.required = required
        self.valid = valid
        self.reason = reason

    def to_dict(self) -> dict:
        return {
            "gate": self.gate_name,
            "required": self.required,
            "status": "valid" if self.valid else "invalid",
            "reason": self.reason
        }


def command_exists(command: str) -> bool:
    """检查命令是否存在

    通过 shell 的 which/where 命令检查可执行文件是否存在。
    支持 Windows (where) 和 Unix (which)。
    """
    try:
        # 提取命令的第一部分(可执行文件名)
        cmd_parts = command.split()
        if not cmd_parts:
            return False

        # 处理 Python 脚本
        if cmd_parts[0] in ["python", "python3"]:
            if len(cmd_parts) >= 2 and cmd_parts[1] == "-m":
                # python -m <module>:信任 python 可用,模块加载由实际执行验证
                return True
            if len(cmd_parts) >= 2:
                script_path = PROJECT_ROOT / cmd_parts[1]
                return script_path.exists()
            return True

        # 对于其他命令,使用 which/where 检查
        check_cmd = "where" if os.name == "nt" else "which"
        result = subprocess.run(
            [check_cmd, cmd_parts[0]],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, Exception):
        return False


def command_executable(command: str) -> Tuple[bool, str]:
    """检查命令是否可执行

    通过实际运行命令(带 --help/--version 或直接执行)来验证。
    返回 (executable, error_message)。
    """
    try:
        # 提取命令的第一部分
        cmd_parts = command.split()
        if not cmd_parts:
            return False, "empty command"

        # 对于 Python 脚本,检查语法是否正确
        if cmd_parts[0] in ["python", "python3"]:
            if len(cmd_parts) >= 2 and cmd_parts[1] == "-m":
                # python -m <module>:模块加载由实际执行验证,这里仅信任 python 可用
                return True, ""
            if len(cmd_parts) >= 2:
                script_path = PROJECT_ROOT / cmd_parts[1]
                if script_path.exists():
                    result = subprocess.run(
                        [sys.executable, "-m", "py_compile", str(script_path)],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    if result.returncode != 0:
                        return False, f"script compile error: {result.stderr.strip()[:100]}"
                    return True, ""
                return False, f"script not found: {cmd_parts[1]}"
            return True, ""

        # 对于 npm/npx 命令,检查是否安装
        if cmd_parts[0] in ["npm", "npx"]:
            # 在 Windows 上需要 .cmd 后缀
            check_cmd = f"npm.cmd --version" if os.name == "nt" else "npm --version"
            result = subprocess.run(
                check_cmd if os.name == "nt" else cmd_parts[0].split(),
                capture_output=True,
                text=True,
                timeout=10,
                shell=(os.name == "nt")
            )
            if result.returncode != 0:
                return False, f"{cmd_parts[0]} not available"
            return True, ""

        # 对于其他命令,尝试执行 --version 或 --help
        for flag in ["--version", "--help", "-v"]:
            test_cmd = f"{cmd_parts[0]} {flag}"
            result = subprocess.run(
                test_cmd.split(),
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return True, ""

        # 如果 --version/--help 都失败,尝试直接执行
        result = subprocess.run(
            cmd_parts[0].split(),
            capture_output=True,
            text=True,
            timeout=5
        )
        # 如果命令存在但执行失败,仍然认为可执行
        if "not found" not in result.stderr.lower():
            return True, ""

        return False, f"command not found: {cmd_parts[0]}"

    except subprocess.TimeoutExpired:
        return False, "command timeout"
    except Exception as e:
        return False, str(e)


def validate_quality_gates(required_only: bool = False) -> Dict:
    """验证所有质量门禁

    从 harness.json 读取 quality_gates 配置,检查每个门禁命令是否存在和可执行。

    返回字典包含:
    - valid: 有效门禁列表
    - missing: 缺失门禁列表 (命令不存在)
    - invalid: 无效门禁列表 (命令存在但不可执行)
    - required_missing: 缺失的必需门禁 (导致 FAIL 的关键)
    """
    if not HARNESS_CONFIG.exists():
        return {
            "error": f"harness.json not found at {HARNESS_CONFIG}",
            "valid": [],
            "missing": [],
            "invalid": [],
            "required_missing": []
        }

    try:
        with open(HARNESS_CONFIG, "r", encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        return {
            "error": f"harness.json parse error: {e}",
            "valid": [],
            "missing": [],
            "invalid": [],
            "required_missing": []
        }

    # 读取必需和可选门禁列表
    pipeline = config.get("pipeline", {})
    required_gates = pipeline.get("required_gates", [])
    optional_gates = pipeline.get("optional_gates_on_stop", [])

    # 读取语言相关的命令
    # 语言 profile 优先(应用项目模式);profile 未提供时回退到 quality_gates
    # (框架模式或 project.language 未配置时,build/typecheck/tests/lint 由 quality_gates 提供)
    project = config.get("project", {})
    language = project.get("language", "")
    language_profiles = config.get("language_profiles", {})
    quality_gates = config.get("quality_gates", {})
    profile = language_profiles.get(language, {}) if language else {}

    gate_commands = {}
    for gate_name, profile_key, qg_key in [
        ("build", "build_command", "build_command"),
        ("typecheck", "typecheck_command", "typecheck_command"),
        ("tests", "test_command", "test_command"),
        ("lint", "lint_command", "lint_command"),
    ]:
        gate_commands[gate_name] = profile.get(profile_key, "") or quality_gates.get(qg_key, "")

    # 通用命令始终从 quality_gates 读取
    gate_commands["security"] = quality_gates.get("security_scan_command", "")
    gate_commands["consistency"] = quality_gates.get("consistency_check_command", "")
    gate_commands["smoke"] = quality_gates.get("smoke_test_command", "")
    gate_commands["diff"] = quality_gates.get("diff_command", "")

    # framework_mode=true 时,框架仓库本身没有应用级 lint(语法已由 typecheck 覆盖),
    # optional 门禁缺命令视为 intentionally disabled 而非 invalid。
    # required 门禁不受影响 — 必需门禁缺命令仍然 FAIL。
    framework_mode = quality_gates.get("framework_mode", False)

    # 验证结果
    valid = []
    missing = []
    invalid = []
    disabled = []
    required_missing = []

    all_gates = required_gates + (optional_gates if not required_only else [])

    for gate in all_gates:
        is_required = gate in required_gates

        # 门禁缺定义或命令为空
        gate_undefined = gate not in gate_commands
        command_empty = (not gate_undefined) and (not gate_commands[gate].strip())

        if gate_undefined or command_empty:
            # framework_mode 下,optional 门禁缺命令视为 intentionally disabled
            if framework_mode and not is_required:
                reason = "framework_mode: intentionally disabled (no app-level lint in framework repo)"
                disabled.append(ValidationResult(gate, is_required, True, reason))
                continue
            # 否则报 invalid
            if gate_undefined:
                reason = f"gate '{gate}' not defined in harness.json"
            else:
                reason = f"command for gate '{gate}' is empty"
            result = ValidationResult(gate, is_required, False, reason)
            invalid.append(result)
            if is_required:
                required_missing.append(gate)
            continue

        command = gate_commands[gate].strip()

        # 检查命令是否存在
        if not command_exists(command):
            reason = f"command not found: {command.split()[0]}"
            result = ValidationResult(gate, gate in required_gates, False, reason)
            missing.append(result)
            if gate in required_gates:
                required_missing.append(gate)
            continue

        # 检查命令是否可执行
        executable, error = command_executable(command)
        if not executable:
            result = ValidationResult(gate, gate in required_gates, False, error)
            invalid.append(result)
            if gate in required_gates:
                required_missing.append(gate)
        else:
            result = ValidationResult(gate, gate in required_gates, True, "")
            valid.append(result)

    return {
        "valid": [r.to_dict() for r in valid],
        "missing": [r.to_dict() for r in missing],
        "invalid": [r.to_dict() for r in invalid],
        "disabled": [r.to_dict() for r in disabled],
        "required_missing": required_missing,
        "total_checked": len(all_gates),
        "total_valid": len(valid),
        "total_missing": len(missing),
        "total_invalid": len(invalid),
        "total_disabled": len(disabled)
    }


def print_human(result: Dict) -> int:
    """打印人类可读的报告"""
    if "error" in result:
        print(f"ERROR: {result['error']}")
        return 1

    print("Quality Gate Dependency Check Report")
    print("=" * 50)

    valid = result.get("valid", [])
    missing = result.get("missing", [])
    invalid = result.get("invalid", [])
    disabled = result.get("disabled", [])
    required_missing = result.get("required_missing", [])

    total = result.get("total_checked", 0)
    total_valid = result.get("total_valid", 0)
    total_disabled = result.get("total_disabled", 0)

    print(f"\nTotal: {total_valid}/{total} gates valid" + (f", {total_disabled} disabled" if total_disabled else ""))

    if valid:
        print(f"\n[OK] Valid gates ({len(valid)}):")
        for v in valid:
            req = "[REQUIRED]" if v["required"] else "[OPTIONAL]"
            print(f"  {req} {v['gate']}")

    if disabled:
        print(f"\n[-] Disabled gates ({len(disabled)}):")
        for d in disabled:
            print(f"  [OPTIONAL] {d['gate']}: {d['reason']}")

    if missing:
        print(f"\n[X] Missing gates ({len(missing)}):")
        for m in missing:
            req = "[REQUIRED]" if m["required"] else "[OPTIONAL]"
            print(f"  {req} {m['gate']}: {m['reason']}")

    if invalid:
        print(f"\n[!] Invalid gates ({len(invalid)}):")
        for i in invalid:
            req = "[REQUIRED]" if i["required"] else "[OPTIONAL]"
            print(f"  {req} {i['gate']}: {i['reason']}")

    print("\n" + "=" * 50)

    if required_missing:
        print(f"FAIL: {len(required_missing)} required gate(s) missing/invalid")
        print(f"Missing required gates: {', '.join(required_missing)}")
        return 1
    elif missing or invalid:
        print("WARNING: Some optional gates missing/invalid, but initialization continues")
        return 0
    else:
        if disabled:
            print(f"PASS: All gates valid ({len(disabled)} intentionally disabled under framework_mode)")
        else:
            print("PASS: All gates valid")
        return 0


def print_json(result: Dict) -> int:
    """打印机器可读的 JSON 报告"""
    if "error" in result:
        output = {
            "status": "ERROR",
            "error": result["error"],
            "required_missing": [],
            "exit_code": 1
        }
    else:
        required_missing = result.get("required_missing", [])
        if required_missing:
            status = "FAIL"
            exit_code = 1
        elif result.get("missing") or result.get("invalid"):
            status = "WARNING"
            exit_code = 0
        else:
            status = "PASS"
            exit_code = 0

        output = {
            "status": status,
            "summary": {
                "total": result.get("total_checked", 0),
                "valid": result.get("total_valid", 0),
                "missing": result.get("total_missing", 0),
                "invalid": result.get("total_invalid", 0),
                "disabled": result.get("total_disabled", 0)
            },
            "valid": result.get("valid", []),
            "missing": result.get("missing", []),
            "invalid": result.get("invalid", []),
            "disabled": result.get("disabled", []),
            "required_missing": required_missing,
            "exit_code": exit_code
        }

    print(json.dumps(output, indent=2, ensure_ascii=False))
    return output["exit_code"]


def main():
    parser = argparse.ArgumentParser(description="质量门禁依赖检查")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    parser.add_argument("--required-only", action="store_true", help="仅检查必需门禁")
    args = parser.parse_args()

    result = validate_quality_gates(required_only=args.required_only)

    if args.json:
        exit_code = print_json(result)
    else:
        exit_code = print_human(result)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
