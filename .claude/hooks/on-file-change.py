"""on-file-change.py — File Change Tracker
Triggered by Claude Code PostToolUse hook (Write|Edit tools)
Records files modified in this session for use by /harness-save
"""
import sys, json, os, signal, atexit
from datetime import datetime, timezone

# Windows pipe protection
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
    """Return a stable project-relative path with forward slashes."""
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
        print(f'[on-file-change] stdin read error: {e}', file=sys.stderr)
        return

    if not raw:
        return

    try:
        data = json.loads(raw)
    except Exception as e:
        print(f'[on-file-change] JSON parse error: {e}', file=sys.stderr)
        return

    tool_input = data.get('tool_input', {})
    file_path = tool_input.get('file_path', '') or tool_input.get('path', '')

    if not file_path:
        return

    # Locate project directory and tracking file
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    harness_dir = os.path.join(project_dir, '.harness')
    tracking_file = os.path.join(harness_dir, '.session-changes.txt')

    rel_path = normalize_project_path(project_dir, file_path)
    if not rel_path:
        return

    # Skip Harness internal state and hook itself to avoid circular tracking and noise.
    skip_prefixes = ('.harness/', '.claude/hooks/')
    skip_names = {'.dirty-marker.json', '.session-changes.txt'}
    if rel_path.startswith(skip_prefixes) or os.path.basename(rel_path) in skip_names:
        return

    os.makedirs(harness_dir, exist_ok=True)

    # Dedup: each file recorded only once, exact match on split path to avoid substring false positives.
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

    # Append record
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        with open(tracking_file, 'a', encoding='utf-8') as f:
            f.write(f'{timestamp}|{rel_path}\n')
    except Exception:
        pass

if __name__ == '__main__':
    main()
