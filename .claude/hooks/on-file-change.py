"""on-file-change.py — 文件变更跟踪器
由 Claude Code PostToolUse 钩子触发(Write|Edit 工具)
记录本会话中修改的文件, 供 /harness-save 使用
"""
import sys, json, os, signal, atexit
from datetime import datetime, timezone

# Windows 管道保护
try:
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
except (AttributeError, OSError):
    pass

def _suppress_broken_pipe():
    try:
        sys.stdout.close()
    except Exception:
        pass
    try:
        sys.stderr.close()
    except Exception:
        pass

atexit.register(_suppress_broken_pipe)

def normalize_project_path(project_dir, file_path):
    """返回稳定的项目相对路径(使用正斜杠)。"""
    candidate = file_path
    if not os.path.isabs(candidate):
        candidate = os.path.join(project_dir, candidate)

    try:
        rel = os.path.relpath(os.path.normpath(candidate), project_dir)
    except ValueError:
        return None

    if rel.startswith('..'):
        return None

    return rel.replace(os.sep, '/')

def main():
    try:
        raw = sys.stdin.read()
    except Exception as e:
        print(f'[on-file-change] stdin 读取错误: {e}', file=sys.stderr)
        return

    if not raw:
        return

    try:
        data = json.loads(raw)
    except Exception as e:
        print(f'[on-file-change] JSON 解析错误: {e}', file=sys.stderr)
        return

    tool_input = data.get('tool_input', {})
    file_path = tool_input.get('file_path', '') or tool_input.get('path', '')

    if not file_path:
        return

    # 定位项目目录和跟踪文件
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    harness_dir = os.path.join(project_dir, '.harness')
    tracking_file = os.path.join(harness_dir, '.session-changes.txt')

    rel_path = normalize_project_path(project_dir, file_path)
    if not rel_path:
        return

    # 跳过 Harness 内部状态和钩子自身, 以避免循环跟踪和噪声。
    skip_prefixes = ('.harness/', '.claude/hooks/')
    skip_names = {'.dirty-marker.json', '.session-changes.txt'}
    if rel_path.startswith(skip_prefixes) or os.path.basename(rel_path) in skip_names:
        return

    os.makedirs(harness_dir, exist_ok=True)

    # 去重: 每个文件只记录一次, 对分割后的路径进行精确匹配以避免子串误判。
    existing_paths = set()
    if os.path.exists(tracking_file):
        try:
            with open(tracking_file, 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.rstrip('\n').split('|', 1)
                    if len(parts) == 2:
                        existing_paths.add(parts[1])
        except Exception:
            pass

    if rel_path in existing_paths:
        return

    # 追加记录
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        with open(tracking_file, 'a', encoding='utf-8') as f:
            f.write(f'{timestamp}|{rel_path}\n')
    except Exception:
        pass

if __name__ == '__main__':
    main()
