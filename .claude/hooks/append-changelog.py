"""append-changelog.py — Append Changelog

Usage (three methods):
  python .claude/hooks/append-changelog.py <json-line>
  echo '<json>' | python .claude/hooks/append-changelog.py --stdin
  python .claude/hooks/append-changelog.py --json-file <path>
"""
import sys, os, json
from datetime import datetime, timezone

def main():
    json_line = None

    if len(sys.argv) >= 2 and sys.argv[1] == '--stdin':
        # Read from stdin (solves PowerShell double quote loss issue)
        json_line = sys.stdin.read().strip()
    elif len(sys.argv) >= 3 and sys.argv[1] == '--json-file':
        # Read from file
        try:
            with open(sys.argv[2], 'r', encoding='utf-8') as f:
                json_line = f.read().strip()
        except Exception as e:
            print(f'Error: Cannot read file {sys.argv[2]}: {e}', file=sys.stderr)
            sys.exit(1)
    elif len(sys.argv) >= 2:
        # Direct command line argument
        json_line = sys.argv[1]
    else:
        # Try stdin fallback
        if not sys.stdin.isatty():
            json_line = sys.stdin.read().strip()
        if not json_line:
            print('Usage: append-changelog.py <json-line>', file=sys.stderr)
            print('      echo <json> | append-changelog.py --stdin', file=sys.stderr)
            print('      append-changelog.py --json-file <path>', file=sys.stderr)
            sys.exit(1)

    if not json_line.startswith('{'):
        print('Error: Input is not a JSON object', file=sys.stderr)
        sys.exit(1)

    try:
        data = json.loads(json_line)
    except json.JSONDecodeError:
        print('Error: JSON parsing failed', file=sys.stderr)
        sys.exit(1)

    if 'ts' not in data:
        data['ts'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        json_line = json.dumps(data, ensure_ascii=False)

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    changelog = os.path.join(project_dir, '.harness', 'changes', 'change-log.jsonl')

    os.makedirs(os.path.dirname(changelog), exist_ok=True)

    with open(changelog, 'a', encoding='utf-8') as f:
        f.write(json_line + '\n')

    print(f'Appended to {changelog}')

if __name__ == '__main__':
    main()
