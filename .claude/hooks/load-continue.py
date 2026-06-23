#!/usr/bin/env python3
"""SessionStart hook: inject CONTINUE.md content as additional context.

读取项目根的 CONTINUE.md(由 Claude 在每次会话结束前更新),
用 <session_continuity> 标记包裹后输出。Claude Code 会把 stdout
作为 additional context 注入到新会话开始时。

设计要点:
- CONTINUE.md 不存在或为空时静默退出(不污染首次启动的上下文)
- 读取出错时不阻断会话启动(只 stderr 警告)
- 输出用 XML 标签包裹,便于 Claude 识别这是注入的会话连续性上下文
- **强制 UTF-8 字节输出** — 绕过 Windows 中文系统默认的 cp936 stdout 编码,
  避免 Claude Code 读到乱码
- 跨平台纯 Python,无 shell 依赖
"""
import sys
from pathlib import Path

CONTINUE_FILE = Path(__file__).resolve().parents[2] / "CONTINUE.md"


def _emit_bytes(stream, text: str) -> None:
    """Write UTF-8 bytes to a stream, bypassing platform-default encoding."""
    try:
        stream.buffer.write(text.encode("utf-8"))
        stream.buffer.flush()
    except (AttributeError, ValueError):
        # Fallback: stream has no .buffer (e.g., already bytes-only) — best effort
        stream.write(text)
        stream.flush()


def main() -> int:
    if not CONTINUE_FILE.exists():
        return 0

    try:
        content = CONTINUE_FILE.read_text(encoding="utf-8").strip()
    except Exception as e:
        _emit_bytes(sys.stderr, f"[load-continue] WARNING: failed to read CONTINUE.md: {e}\n")
        return 0

    if not content:
        return 0

    output = (
        "<session_continuity>\n"
        "这是上次会话结束前更新的 CONTINUE.md 内容(由 SessionStart hook 自动注入)。\n"
        "请优先按 \"下一步具体动作\" 接着干;若用户指派新任务,先更新 CONTINUE.md 的 \"当前任务\" 章节。\n\n"
        f"{content}\n"
        "</session_continuity>\n"
    )
    _emit_bytes(sys.stdout, output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
