"""diff-stat.py - 跨平台 git diff 摘要。

默认行为报告当前工作区/暂存区的变更。当工作区干净时, 只有在上一次提交看起来是
Harness 功能提交的情况下, 才会回退到该提交。这避免在干净的 harness 分支上把
框架维护提交报告为"当前 diff"。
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

    # 使用与 stat 相同的基线提取文件列表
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

    # 若 name-only 也失败, 则尝试从 stat 输出中解析文件名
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
