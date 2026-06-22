"""create-change-dir.py — Change Directory Auto-Creation
Usage: python .claude/hooks/create-change-dir.py <type> <name>
Example: python .claude/hooks/create-change-dir.py feat user-auth
"""
import sys, os
from datetime import datetime, timezone

def _sanitize_path_component(value: str) -> str:
    """Sanitize path component to prevent path traversal"""
    import re
    value = os.path.basename(value)
    value = re.sub(r'[^\w\-.]', '-', value)
    return value.strip('-') or 'unnamed'


def main():
    if len(sys.argv) < 3:
        print('Usage: create-change-dir.py <type> <name>', file=sys.stderr)
        sys.exit(1)

    change_type = _sanitize_path_component(sys.argv[1])
    name = _sanitize_path_component(sys.argv[2])
    date_str = datetime.now(timezone.utc).strftime('%Y%m%d')

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    change_dir = os.path.join(project_dir, '.harness', 'changes', f'{change_type}-{name}-{date_str}')

    if os.path.isdir(change_dir):
        print(change_dir)
        return

    for sub in ['analysis', 'coding', 'review', 'verification']:
        os.makedirs(os.path.join(change_dir, sub), exist_ok=True)

    summary_path = os.path.join(change_dir, 'summary.md')
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(f"""# Change Summary: {name}

## Basic Information
- Type: {change_type}
- Created: {date_str}
- Status: In Progress

## Stage Status
| Stage | Status | Review Rounds | Notes |
|-------|--------|---------------|-------|
| Requirements Analysis | Pending | - | - |
| Coding Implementation | Pending | - | - |
| Review Check | Pending | - | - |
| Verification Pass | Pending | - | - |
| Delivery Confirmation | Pending | - | - |

## Features Involved
(To be filled by Agent)

## Key Decisions
(To be filled by Agent)
""")

    print(change_dir)

if __name__ == '__main__':
    main()
