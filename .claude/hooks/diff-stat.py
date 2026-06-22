"""diff-stat.py - cross-platform git diff summary.

Default behavior reports current working/staged changes. If the working tree is
clean, it only falls back to the last commit when that commit looks like a
Harness feature commit. This avoids reporting framework maintenance commits as
the "current diff" on a clean harness branch.
"""
import subprocess, sys, os, json


def run_git(project_dir, args, timeout=10):
    return subprocess.run(
        ['git', *args],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        cwd=project_dir,
        timeout=timeout
    )


def last_commit_is_feature(project_dir):
    try:
        result = run_git(project_dir, ['log', '-1', '--format=%B'])
    except Exception:
        return False
    if result.returncode != 0:
        return False
    message = result.stdout
    return 'Harness-Feature-ID:' in message or '[feature:' in message.lower()

def main():
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    include_last_commit = '--include-last-commit' in sys.argv
    stat_output = ''
    files_list = []
    used_baseline = 'none'

    baselines = [
        ('working', ['git', 'diff', '--stat']),
        ('staged', ['git', 'diff', '--stat', '--cached']),
    ]
    if include_last_commit or last_commit_is_feature(project_dir):
        baselines.append(('HEAD~1', ['git', 'diff', '--stat', 'HEAD~1']))

    for name, cmd in baselines:
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                cwd=project_dir,
                timeout=10
            )
            if result.returncode == 0 and result.stdout.strip():
                stat_output = result.stdout.strip()
                used_baseline = name
                break
        except Exception:
            pass

    # Extract file list using the same baseline as stat
    if stat_output and used_baseline:
        baseline_name_args = {
            'working': ['git', 'diff', '--name-only'],
            'staged': ['git', 'diff', '--name-only', '--cached'],
            'HEAD~1': ['git', 'diff', '--name-only', 'HEAD~1'],
        }
        try:
            name_result = subprocess.run(
                baseline_name_args[used_baseline],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                cwd=project_dir,
                timeout=10
            )
            if name_result.returncode == 0 and name_result.stdout.strip():
                files_list = [f for f in name_result.stdout.strip().split('\n') if f]
        except Exception:
            pass

    # If name-only also failed, try to parse file names from stat output
    if not files_list and stat_output:
        for line in stat_output.split('\n'):
            line = line.strip()
            if line and 'files changed' not in line and '|' in line:
                filename = line.split('|')[0].strip()
                if filename:
                    files_list.append(filename)

    output = {
        'files_changed': len(files_list),
        'files': files_list,
        'baseline': used_baseline,
        'stat': stat_output
    }
    print(json.dumps(output, ensure_ascii=False))

if __name__ == '__main__':
    main()
