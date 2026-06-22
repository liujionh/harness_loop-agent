"""on-stop.py — Session End Handler

Triggered by Claude Code Stop hook
Design principle: success is silent, failure is detailed

Quality Gate Strategy:
- required gates: determined by pipeline.required_gates, failures block Stop
- optional Stop gates: determined by pipeline.optional_gates_on_stop, failures only warn
- gate commands read dynamically from harness.json, single source of truth

- No changes: completely silent, exit(0)
- Has changes: log state, output recovery hint
- Gate failure: output error details, exit(1)
"""
import sys, os, subprocess, json, signal, atexit
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from run_command import run_pipeline_command

# Windows pipe protection: suppress SIGPIPE / BrokenPipeError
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
    """Read Claude Code hook input from stdin when available."""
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
    """Read harness.json. Returns empty dict if missing or invalid."""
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
    """Optional gates to run on Stop without blocking completion."""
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
            lines = f.read().splitlines()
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
        # Claude Code re-runs Stop hooks after a hook blocks completion.
        # Returning success here prevents an infinite Stop-hook loop.
        sys.exit(0)

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    harness_dir = os.path.join(project_dir, '.harness')

    if not os.path.isdir(harness_dir):
        sys.exit(0)

    errors = []
    warnings = []

    # Quality gate checks: run when harness.json config exists or any package manager files exist
    config = load_harness_config(project_dir)
    # Merge gate commands: language_profiles[language] as base, quality_gates as override
    profile_gates = {}
    lang = config.get('project', {}).get('language', 'typescript')
    profiles = config.get('language_profiles', {})
    if lang in profiles:
        profile_gates = profiles[lang]
    quality_overrides = config.get('quality_gates', {})
    # Merge: profile provides language-specific commands, quality_gates overrides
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
        # Read all gate commands dynamically from harness.json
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
                    errors.append(f'[{gate_name} Failed]\nrequired gate has no command configured')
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
        # No harness.json but package manager files exist, run basic quick gates
        tsconfig = os.path.join(project_dir, 'tsconfig.json')
        if os.path.isfile(tsconfig):
            passed, error = run_pipeline_command('TypeCheck', 'npx tsc --noEmit', project_dir, 30)
            if not passed:
                errors.append(error)

        # Only run when package.json has lint script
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

    # Has gate errors, trigger Agent to continue fixing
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

    # Detect unsaved changes
    dirty = False

    # Git change detection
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

    # session-changes.txt should only be dirty when it records changes newer
    # than the latest commit. This prevents stale ignored runtime state from
    # making every framework-branch Stop hook noisy.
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
