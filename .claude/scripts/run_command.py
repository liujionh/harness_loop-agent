"""
run_command.py — Unified Command Execution Utility

Solves three problems:
1. npm/npx need .cmd suffix on Windows
2. Multi-step commands with shell connectors (&&) are split and executed sequentially
3. Unified timeout, cwd, env, and failure reason recording

Usage (import as module):
    from run_command import run_command, run_pipeline_command

    # Single command
    ok, out, err = run_command("npm run build", cwd=".", timeout=120)

    # Multi-step command with && (auto-split sequential execution)
    ok, out, err = run_command("npm install && npm run build", cwd=".")

    # Pipe/redirect command (requires shell=True scenario)
    ok, out, err = run_command("npm audit --json 2>/dev/null", cwd=".", use_shell=True)

    # Structured argv, avoid shell quoting differences
    ok, out, err = run_command(["npm", "run", "build"], cwd=".")

    # Multi-step structured command
    ok, out, err = run_command([["npm", "install"], ["npm", "run", "build"]], cwd=".")
"""
import os
import shlex
import subprocess
from typing import Sequence


# Commands requiring .cmd suffix on Windows
_CMD_SUFFIX_MAP = {
    "npm": "npm.cmd",
    "npx": "npx.cmd",
}


def _resolve_cmd(name: str) -> str:
    """Map npm/npx to npm.cmd/npx.cmd on Windows"""
    if os.name == "nt":
        return _CMD_SUFFIX_MAP.get(name, name)
    return name


def _split_chain(command: str) -> list[str]:
    """Split command chain by && (only supports &&, not ||).
    Commands containing ||, |, >, <, 2> are not split and executed by shell.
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
    """Execute command, return (success, stdout, stderr).

    Split && chained commands into multi-step sequential execution.
    Commands with pipes/redirects use shell=True (only when use_shell=True or shell operators detected).
    """
    if isinstance(command, (list, tuple)):
        return _run_structured(command, cwd, timeout, env)

    if use_shell or _needs_shell(command):
        return _run_with_shell(command, cwd, timeout, env)

    steps = _split_chain(command)
    if len(steps) <= 1:
        return _run_single(command, cwd, timeout, env)

    # Multi-step sequential execution: stop on any failure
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
    """Execute structured command.

    ["npm", "run", "build"] represents single argv;
    [["npm", "install"], ["npm", "test"]] represents multi-step sequential execution.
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
    """Detect if command contains shell operators requiring shell interpretation"""
    shell_ops = ["||", "|", ">", "<", "2>", "$(", "`"]
    return any(op in command for op in shell_ops)


def _run_with_shell(
    command: str, cwd: str | None, timeout: int, env: dict | None
) -> tuple[bool, str, str]:
    """Execute using shell=True (for commands with pipes/redirects)"""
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
    """Execute single command (no shell connectors)"""
    try:
        parts = shlex.split(command, posix=os.name != "nt")
        return _run_argv(parts, cwd, timeout, env)
    except Exception as e:
        return False, "", str(e)


def _run_argv(
    parts: list[str], cwd: str | None, timeout: int, env: dict | None
) -> tuple[bool, str, str]:
    """Execute argv command, handle Windows npm/npx suffix."""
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
    """Gate-specific: run single gate command, return (pass, error_message).
    Silent on success (return empty string), return formatted error on failure.
    """
    ok, stdout, stderr = run_command(command, cwd=cwd, timeout=timeout)
    if not ok:
        error = f"[{name} Failed]\n{stdout}\n{stderr}"
        return False, error
    return True, ""
