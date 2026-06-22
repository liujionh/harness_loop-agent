"""security-scan.py — Cross-platform Security Pattern Scanner
Reads security_patterns from harness.json and scans source code and env config entry points using Python re.
Usage: python .claude/hooks/security-scan.py
Exit 0 = zero findings, Exit 1 = leakage risk, Exit 2 = configuration error
"""
import sys, os, re, json

def load_patterns(harness_json_path):
    try:
        with open(harness_json_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config.get('quality_gates', {}).get('security_patterns', [])
    except Exception:
        return []

def compile_patterns(raw_patterns):
    compiled = []
    for p in raw_patterns:
        try:
            compiled.append(re.compile(p))
        except re.error as exc:
            print(f'Invalid security pattern: {p}', file=sys.stderr)
            print(f'  {exc}', file=sys.stderr)
            sys.exit(2)
    return compiled

def should_scan_file(path):
    return path.endswith((
        '.ts', '.tsx', '.js', '.jsx', '.py',
        '.env', '.env.local', '.env.production', '.env.development',
        '.yaml', '.yml', '.toml', '.json', '.config.ts', '.config.js'
    ))


def redact_line(line, pattern):
    try:
        regex = re.compile(pattern)
    except re.error:
        return '<redacted>'
    return regex.sub('<redacted>', line)


def iter_candidate_files(project_dir):
    skip_dirs = {
        '.git', '.harness', 'node_modules', 'dist', 'build', 'coverage',
        '.next', '__pycache__', '.mypy_cache', '.ruff_cache'
    }
    source_roots = [
        'src', 'backend', 'web/src', 'web/app', 'web/lib', 'web/components',
        'app', 'lib', 'components', 'config'
    ]

    seen = set()

    def emit(path):
        path = os.path.normpath(path)
        if path in seen or not os.path.isfile(path):
            return
        seen.add(path)
        yield path

    for name in os.listdir(project_dir):
        if name.startswith('.env') or name in ('package.json', 'pyproject.toml', 'requirements.txt'):
            yield from emit(os.path.join(project_dir, name))

    for rel_root in source_roots:
        full_root = os.path.join(project_dir, rel_root)
        if not os.path.isdir(full_root):
            continue
        for root, dirs, files in os.walk(full_root):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fname in files:
                fpath = os.path.join(root, fname)
                if should_scan_file(fpath):
                    yield from emit(fpath)

def scan_files(project_dir, compiled):
    if not compiled:
        return []

    findings = []
    for fpath in iter_candidate_files(project_dir):
        try:
            with open(fpath, 'r', encoding='utf-8', errors='replace') as f:
                for lineno, line in enumerate(f, 1):
                    for pat in compiled:
                        if pat.search(line):
                            redacted = redact_line(line.strip(), pat.pattern)
                            findings.append((fpath, lineno, redacted, pat.pattern))
        except Exception:
            continue
    return findings

def get_source_dirs(project_dir):
    """Collect all possible source directories"""
    dirs = []
    for candidate in ['src', 'backend/src', 'web/src']:
        full = os.path.join(project_dir, candidate)
        if os.path.isdir(full):
            dirs.append(full)
    return dirs

def main():
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    harness_json = os.path.join(project_dir, '.harness', 'config', 'harness.json')

    patterns = load_patterns(harness_json)
    if not patterns:
        print('Security scan: SKIP — no security_patterns configured in harness.json', file=sys.stderr)
        sys.exit(0)

    compiled = compile_patterns(patterns)

    src_dirs = get_source_dirs(project_dir)
    has_env = any(name.startswith('.env') for name in os.listdir(project_dir))
    if not src_dirs and not has_env:
        print('Security scan: SKIP — no source or env files found', file=sys.stderr)
        sys.exit(0)

    findings = scan_files(project_dir, compiled)

    if not findings:
        print('Security scan: 0 findings')
        sys.exit(0)

    print(f'Security scan: {len(findings)} finding(s)')
    for fpath, lineno, line, pattern in findings:
        rel = os.path.relpath(fpath, project_dir).replace(os.sep, '/')
        print(f'  {rel}:{lineno} matched /{pattern}/')
        print(f'    {line}')
    sys.exit(1)

if __name__ == '__main__':
    main()
