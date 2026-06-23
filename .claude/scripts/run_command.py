"""
run_command.py — 统一命令执行工具

解决三个问题:
1. npm/npx 在 Windows 上需要 .cmd 后缀
2. 带 shell 连接符(&&)的多步命令会被拆分并按顺序执行
3. 统一的 timeout、cwd、env 以及失败原因记录

用法(作为模块导入):
    from run_command import run_command, run_pipeline_command

    # 单条命令
    ok, out, err = run_command("npm run build", cwd=".", timeout=120)

    # 带 && 的多步命令(自动拆分按顺序执行)
    ok, out, err = run_command("npm install && npm run build", cwd=".")

    # 管道/重定向命令(需要 shell=True 的场景)
    ok, out, err = run_command("npm audit --json 2>/dev/null", cwd=".", use_shell=True)

    # 结构化 argv,避免 shell 引号差异
    ok, out, err = run_command(["npm", "run", "build"], cwd=".")

    # 多步结构化命令
    ok, out, err = run_command([["npm", "install"], ["npm", "run", "build"]], cwd=".")
"""
import os
import shlex
import subprocess
from typing import Sequence


# 在 Windows 上需要 .cmd 后缀的命令
_CMD_SUFFIX_MAP = {
    "npm": "npm.cmd",
    "npx": "npx.cmd",
}


def _resolve_cmd(name: str) -> str:
    """在 Windows 上将 npm/npx 映射为 npm.cmd/npx.cmd"""
    if os.name == "nt":
        return _CMD_SUFFIX_MAP.get(name, name)
    return name


def _split_chain(command: str) -> list[str]:
    """按 && 拆分命令链(仅支持 &&,不支持 ||)。
    含有 ||、|、>、<、2> 的命令不会被拆分,而是交给 shell 执行。
    """
    shell_chars = ["||", "|", ">", "<", "2>", "2>/dev/null"]
    for ch in shell_chars:
        if ch in command:
            return [command]

    parts = command.split("&&")
    return [p.strip() for p in parts if p.strip()]


CommandSpec = str | Sequence[str] | Sequence[Sequence[str]]


def run_command(
    command: CommandSpec,
    cwd: str | None = None,
    timeout: int = 120,
    env: dict | None = None,
    use_shell: bool = False,
) -> tuple[bool, str, str]:
    """执行命令,返回 (success, stdout, stderr)。

    将 && 串联的命令拆分为多步按顺序执行。
    带管道/重定向的命令使用 shell=True(仅当 use_shell=True 或检测到 shell 操作符时)。
    """
    if isinstance(command, (list, tuple)):
        return _run_structured(command, cwd, timeout, env)

    if use_shell or _needs_shell(command):
        return _run_with_shell(command, cwd, timeout, env)

    steps = _split_chain(command)
    if len(steps) <= 1:
        return _run_single(command, cwd, timeout, env)

    # 多步顺序执行:任一步失败即停止
    all_stdout = []
    all_stderr = []
    for step in steps:
        ok, out, err = _run_single(step, cwd, timeout, env)
        all_stdout.append(out)
        all_stderr.append(err)
        if not ok:
            return False, "\n".join(all_stdout), "\n".join(all_stderr)

    return True, "\n".join(all_stdout), "\n".join(all_stderr)


def _run_structured(
    command: Sequence[str] | Sequence[Sequence[str]],
    cwd: str | None,
    timeout: int,
    env: dict | None,
) -> tuple[bool, str, str]:
    """执行结构化命令。

    ["npm", "run", "build"] 表示单个 argv;
    [["npm", "install"], ["npm", "test"]] 表示多步顺序执行。
    """
    if not command:
        return False, "", "empty command"

    first = command[0]
    if isinstance(first, (list, tuple)):
        all_stdout = []
        all_stderr = []
        for step in command:  # type: ignore[assignment]
            ok, out, err = _run_argv([str(p) for p in step], cwd, timeout, env)
            all_stdout.append(out)
            all_stderr.append(err)
            if not ok:
                return False, "\n".join(all_stdout), "\n".join(all_stderr)
        return True, "\n".join(all_stdout), "\n".join(all_stderr)

    return _run_argv([str(p) for p in command], cwd, timeout, env)  # type: ignore[arg-type]


def _needs_shell(command: str) -> bool:
    """检测命令是否含有需要 shell 解释的操作符"""
    shell_ops = ["||", "|", ">", "<", "2>", "$(", "`"]
    return any(op in command for op in shell_ops)


def _run_with_shell(
    command: str, cwd: str | None, timeout: int, env: dict | None
) -> tuple[bool, str, str]:
    """使用 shell=True 执行(用于带管道/重定向的命令)"""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd,
            timeout=timeout,
            env=env,
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", f"timeout ({timeout}s)"
    except Exception as e:
        return False, "", str(e)


def _run_single(
    command: str, cwd: str | None, timeout: int, env: dict | None
) -> tuple[bool, str, str]:
    """执行单条命令(无 shell 连接符)"""
    try:
        parts = shlex.split(command, posix=os.name != "nt")
        return _run_argv(parts, cwd, timeout, env)
    except Exception as e:
        return False, "", str(e)


def _run_argv(
    parts: list[str], cwd: str | None, timeout: int, env: dict | None
) -> tuple[bool, str, str]:
    """执行 argv 命令,处理 Windows 下 npm/npx 的后缀。"""
    try:
        if not parts:
            return False, "", "empty command"
        parts[0] = _resolve_cmd(parts[0])
        result = subprocess.run(
            parts,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=cwd,
            timeout=timeout,
            env=env,
        )
        return result.returncode == 0, result.stdout, result.stderr
    except FileNotFoundError as e:
        missing = parts[0] if parts else "<empty>"
        return False, "", f"command not found: {missing} ({e})"
    except subprocess.TimeoutExpired:
        return False, "", f"timeout ({timeout}s)"
    except Exception as e:
        return False, "", str(e)


def run_pipeline_command(
    name: str, command: str, cwd: str, timeout: int = 60
) -> tuple[bool, str]:
    """质量门禁专用:运行单条质量门禁命令,返回 (pass, error_message)。
    成功时静默(返回空字符串),失败时返回格式化的错误信息。
    """
    ok, stdout, stderr = run_command(command, cwd=cwd, timeout=timeout)
    if not ok:
        error = f"[{name} Failed]\n{stdout}\n{stderr}"
        return False, error
    return True, ""
