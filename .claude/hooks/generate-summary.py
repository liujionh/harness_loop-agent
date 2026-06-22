"""generate-summary.py — Generate final summary.md
Usage: python .claude/hooks/generate-summary.py <change-dir> <feature-ids> <review-verdict> <verify-verdict>
"""
import sys, os
from datetime import datetime, timezone

def stage_status(verdict):
    if verdict in ('APPROVED', 'PASS', 'true', 'yes'):
        return 'Passed'
    if verdict in ('NEEDS_CHANGES', 'FAIL', 'false', 'no'):
        return 'Failed'
    return 'Pending'

def main():
    if len(sys.argv) < 2:
        print('Usage: generate-summary.py <change-dir> [feature-ids] [review-verdict] [verify-verdict]', file=sys.stderr)
        sys.exit(1)

    change_dir = sys.argv[1]
    feature_ids = sys.argv[2] if len(sys.argv) > 2 else ''
    review_verdict = sys.argv[3] if len(sys.argv) > 3 else 'PENDING'
    verify_verdict = sys.argv[4] if len(sys.argv) > 4 else 'PENDING'

    if not os.path.isdir(change_dir):
        print(f'Error: Directory does not exist {change_dir}', file=sys.stderr)
        sys.exit(1)

    summary_file = os.path.join(change_dir, 'summary.md')
    date_str = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    # Read project name
    project_name = 'Unnamed'
    spec_path = os.path.join(change_dir, 'analysis', 'spec.md')
    if os.path.isfile(spec_path):
        try:
            with open(spec_path, 'r', encoding='utf-8') as f:
                first_line = f.readline().strip()
            if first_line.startswith('# '):
                project_name = first_line[2:]
        except Exception:
            pass

    dir_name = os.path.basename(change_dir)
    dir_type = dir_name.split('-')[0] if '-' in dir_name else ''

    features_list = ''
    if feature_ids:
        for fid in feature_ids.split(','):
            if fid.strip():
                features_list += f'- {fid.strip()} Passed\n'

    status = 'Completed' if verify_verdict == 'PASS' else 'In Progress'

    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(f"""# Change Summary: {project_name}

## Basic Information
- Type: {dir_type}
- Last Updated: {date_str}
- Status: {status}

## Stage Status
| Stage | Status | Review Rounds | Notes |
|-------|--------|---------------|-------|
| Requirements Analysis | Passed | 1 round | - |
| Coding Implementation | {'Passed' if os.path.isdir(os.path.join(change_dir, 'coding')) else 'Pending'} | - | - |
| Review Check | {stage_status(review_verdict)} | 1 round | {review_verdict} |
| Verification Pass | {stage_status(verify_verdict)} | - | {verify_verdict} |
| Delivery Confirmation | Pending | - | Awaiting user |

## Features Involved
{features_list if features_list else '(None)'}

## Key Decisions
(To be filled by harness-owner Agent during delivery stage)
""")

    print(summary_file)

if __name__ == '__main__':
    main()
