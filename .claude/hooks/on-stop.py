"""on-stop.py — 会话结束处理器

由 Claude Code Stop 钩子触发
设计原则: 成功保持静默, 失败输出详细信息

质量门禁策略:
- 必需门禁: 由 pipeline.required_gates 决定, 失败会阻塞 Stop
- 可选 Stop 门禁: 由 pipeline.optional_gates_on_stop 决定, 失败仅告警
- 门禁命令从 harness.json 动态读取, 单一真相源

- 无变更: 完全静默, exit(0)
- 有变更: 记录状态, 输出恢复提示
- 门禁失败: 输出错误详情, exit(1)
"""
import sys, os, subprocess, json, signal, atexit
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from run_command import run_pipeline_command

# Windows 管道保护: 抑制 SIGPIPE / BrokenPipeError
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

def safe_print(*args, **kwargs):
    try:
        print(*args, **kwargs)
    except (BrokenPipeError, OSError):
        pass

def load_hook_input() -> dict:
    """在可用时从 stdin 读取 Claude Code 钩子输入。"""
    try:
        raw = sys.stdin.read()
    except Exception:
        return {}
    if not raw.strip():
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}

def load_harness_config(project_dir: str) -> dict:
    """读取 harness.json。若缺失或无效则返回空字典。"""
    config_path = os.path.join(project_dir, '.harness', 'config', 'harness.json')
    if not os.path.isfile(config_path):
        return {}
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def normalize_gate_name(name: str) -> str:
    aliases = {
        'test': 'tests',
        'type_check': 'typecheck',
        'security_scan': 'security',
        'smoke_test': 'smoke',
        'diff_review': 'diff',
    }
    cleaned = (name or '').strip().lower().replace('-', '_')
    return aliases.get(cleaned, cleaned)


def load_required_gates(config: dict) -> set[str]:
    default_required = {'build', 'typecheck', 'tests', 'consistency'}
    configured = config.get('pipeline', {}).get('required_gates')
    if not isinstance(configured, list):
        return default_required
    required = {normalize_gate_name(str(name)) for name in configured if str(name).strip()}
    return required or default_required


def load_optional_stop_gates(config: dict) -> set[str]:
    """在 Stop 时运行的可选门禁, 不阻塞完成。"""
    default_optional = {'lint', 'security', 'diff'}
    configured = config.get('pipeline', {}).get('optional_gates_on_stop')
    if not isinstance(configured, list):
        return default_optional
    return {normalize_gate_name(str(name)) for name in configured if str(name).strip()}


def run_coverage_gate(project_dir: str, min_coverage, test_command: str):
    try:
        min_value = float(min_coverage)
    except (TypeError, ValueError):
        return True, ''
    if min_value <= 0:
        return True, ''

    script = os.path.join(project_dir, '.claude', 'scripts', 'coverage_check.py')
    if not os.path.isfile(script):
        return False, '[Coverage Failed]\ncoverage_check.py not found'

    command = [
        sys.executable,
        script,
        '--project-root',
        project_dir,
        '--min',
        str(min_value),
        '--test-command',
        test_command or '',
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=project_dir,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return False, '[Coverage Failed]\ntimeout (30s)'
    except Exception as exc:
        return False, f'[Coverage Failed]\n{exc}'

    if result.returncode == 0:
        return True, ''
    return False, f'[Coverage Failed]\n{result.stdout}\n{result.stderr}'


def safe_warn(warnings: list[str], message: str):
    if message:
        warnings.append(message)

def parse_iso_timestamp(value: str):
    from datetime import datetime
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except Exception:
        return None


def last_commit_timestamp(project_dir: str):
    try:
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%cI'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=project_dir,
            timeout=5
        )
    except Exception:
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return parse_iso_timestamp(result.stdout.strip())


def session_changes_after_last_commit(session_changes: str, project_dir: str) -> bool:
    if not os.path.isfile(session_changes):
        return False
    try:
        if os.path.getsize(session_changes) == 0:
            return False
        with open(session_changes, 'r', encoding='utf-8', errors='ignore') as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
    except Exception:
        return False

    commit_ts = last_commit_timestamp(project_dir)
    if commit_ts is None:
        return bool(lines)

    saw_timestamp = False
    for line in lines:
        ts_text = line.split('|', 1)[0].strip()
        ts = parse_iso_timestamp(ts_text)
        if ts is None:
            continue
        saw_timestamp = True
        if ts > commit_ts:
            return True
    return False if saw_timestamp else bool(lines)


def main():
    hook_input = load_hook_input()
    if hook_input.get('stop_hook_active'):
        # Claude Code 会在某个钩子阻塞完成之后重新运行 Stop 钩子。
        # 此处返回成功可防止 Stop 钩子陷入死循环。
        sys.exit(0)

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    harness_dir = os.path.join(project_dir, '.harness')

    if not os.path.isdir(harness_dir):
        sys.exit(0)

    errors = []
    warnings = []

    # 质量门禁检查: 当 harness.json 配置存在或任何包管理器文件存在时运行
    config = load_harness_config(project_dir)
    # 合并门禁命令: language_profiles[language] 作为基础, quality_gates 作为覆盖
    profile_gates = {}
    lang = config.get('project', {}).get('language', 'typescript')
    profiles = config.get('language_profiles', {})
    if lang in profiles:
        profile_gates = profiles[lang]
    quality_overrides = config.get('quality_gates', {})
    # 合并: profile 提供语言特定命令, quality_gates 覆盖
    gates = {**profile_gates, **quality_overrides}
    required_gates = load_required_gates(config)
    optional_stop_gates = load_optional_stop_gates(config)
    has_pkg = os.path.isfile(os.path.join(project_dir, 'package.json'))
    has_web_pkg = os.path.isfile(os.path.join(project_dir, 'web', 'package.json'))
    has_pyproject = os.path.isfile(os.path.join(project_dir, 'pyproject.toml'))
    has_backend_pyproject = os.path.isfile(os.path.join(project_dir, 'backend', 'pyproject.toml'))
    has_requirements = os.path.isfile(os.path.join(project_dir, 'requirements.txt'))
    has_any_project = has_pkg or has_web_pkg or has_pyproject or has_backend_pyproject or has_requirements

    if gates and has_any_project:
        # 从 harness.json 动态读取所有门禁命令
        gate_definitions = [
            ('build', 'Build', gates.get('build_command', ''), 120),
            ('typecheck', 'TypeCheck', gates.get('typecheck_command', ''), 60),
            ('lint', 'Lint', gates.get('lint_command', ''), 60),
            ('tests', 'Test', gates.get('test_command', ''), 120),
            ('security', 'Security', gates.get('security_scan_command', ''), 60),
            ('consistency', 'Consistency', gates.get('consistency_check_command', ''), 60),
            ('smoke', 'Smoke', gates.get('smoke_test_command', ''), 120),
            ('diff', 'Diff', gates.get('diff_command', ''), 30),
        ]

        for gate_key, gate_name, command, timeout in gate_definitions:
            required = gate_key in required_gates
            if not required and gate_key not in optional_stop_gates:
                continue
            if not command:
                if required:
                    errors.append(f'[{gate_name} Failed]\n必需门禁未配置命令')
                continue
            passed, error = run_pipeline_command(gate_name, command, project_dir, timeout)
            if not passed:
                if required:
                    errors.append(error)
                else:
                    safe_warn(warnings, error)
                continue

            if gate_key == 'tests' and required:
                cov_ok, cov_error = run_coverage_gate(
                    project_dir,
                    gates.get('min_coverage', 0),
                    command,
                )
                if not cov_ok:
                    errors.append(cov_error)
    elif has_pkg or has_web_pkg or has_pyproject or has_backend_pyproject or has_requirements:
        # 无 harness.json 但存在包管理器文件, 运行基础快速门禁
        tsconfig = os.path.join(project_dir, 'tsconfig.json')
        if os.path.isfile(tsconfig):
            passed, error = run_pipeline_command('TypeCheck', 'npx tsc --noEmit', project_dir, 30)
            if not passed:
                errors.append(error)

        # 仅当 package.json 含 lint 脚本时运行
        for pkg_path in [os.path.join(project_dir, 'package.json'), os.path.join(project_dir, 'web', 'package.json')]:
            if os.path.isfile(pkg_path):
                try:
                    with open(pkg_path, 'r', encoding='utf-8') as f:
                        pkg = json.load(f)
                    if 'lint' in pkg.get('scripts', {}):
                        cwd = os.path.dirname(pkg_path) if pkg_path != os.path.join(project_dir, 'package.json') else project_dir
                        passed, error = run_pipeline_command('Lint', 'npm run lint', cwd, 30)
                        if not passed:
                            errors.append(error)
                except Exception:
                    pass

    # 存在门禁错误, 触发 Agent 继续修复
    if errors:
        safe_print('━━━ Harness Quality Gates Detected Errors ━━━')
        for e in errors:
            safe_print(e)
        safe_print('Please fix the above errors before completing.')
        sys.exit(1)

    if warnings:
        safe_print('━━━ Harness Optional Gate Warnings ━━━')
        for warning in warnings:
            safe_print(warning)

    # 检测未保存的变更
    dirty = False

    # Git 变更检测
    git_dir = os.path.join(project_dir, '.git')
    if os.path.isdir(git_dir):
        try:
            result = subprocess.run(
                ['git', 'status', '--porcelain'],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                cwd=project_dir,
                timeout=10
            )
            if result.stdout.strip():
                dirty = True
        except Exception:
            pass

    # session-changes.txt 仅当记录了比最新提交更新的变更时才应判定为 dirty。
    # 这避免陈旧的、被忽略的运行时状态使框架分支上的每次 Stop 钩子都产生噪声。
    session_changes = os.path.join(harness_dir, '.session-changes.txt')
    if session_changes_after_last_commit(session_changes, project_dir):
        dirty = True

    from datetime import datetime, timezone
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    marker = os.path.join(harness_dir, '.dirty-marker.json')
    try:
        with open(marker, 'w', encoding='utf-8') as f:
            if dirty:
                json.dump({'ts': timestamp, 'status': 'dirty', 'hint': 'run /harness-save'}, f)
            else:
                json.dump({'ts': timestamp, 'status': 'clean'}, f)
    except Exception:
        pass

    if dirty:
        safe_print('[Harness] Unsaved changes detected. Next session please run /harness-resume --latest to restore work.')
        safe_print('[Harness] To save current state, please run /harness-save.')

    sys.exit(0)

if __name__ == '__main__':
    main()
