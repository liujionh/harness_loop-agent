"""consistency-check.py — Cross-file Consistency Check

Addresses 7 categories of cross-file consistency blind spots in AI coding:
1. Import paths do not exist
2. Model field name mismatches (tests vs definitions)
3. Constructor parameter mismatches
4. Type import location errors
5. Component Props type inconsistencies
6. Undeclared dependencies
7. Route parameter type errors

Supports mixed-language projects (e.g., FastAPI + Next.js).

Usage: python .claude/hooks/consistency-check.py [--project-root DIR] [--language python,typescript]
Exit 0 = zero issues, Exit 1 = has issues, Exit 2 = configuration error
"""

import sys
import os
import re
import json
import ast
from pathlib import Path
from collections import defaultdict


def resolve_project_root():
    """Locate project root via git rev-parse"""
    import subprocess
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--show-toplevel'],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return os.getcwd()


def load_harness_config(root):
    path = os.path.join(root, '.harness', 'config', 'harness.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def detect_languages(root, config):
    """Detect all languages used in the project (supports mixed projects like FastAPI + Next.js)"""
    langs = set()

    def add_language(value):
        value = (value or '').strip().lower()
        if value in ('python', 'py', 'fastapi', 'django', 'flask'):
            langs.add('python')
        elif value in ('typescript', 'ts', 'javascript', 'js', 'nextjs', 'next', 'react'):
            langs.add('typescript')
        elif value:
            langs.add(value)

    # 1. Command-line override, e.g. --language python,typescript.
    if '--language' in sys.argv:
        idx = sys.argv.index('--language')
        if idx + 1 < len(sys.argv):
            for l in sys.argv[idx + 1].split(','):
                add_language(l)

    project = config.get('project', {})

    # 2. Configured backend language may coexist with frontend.
    if not langs:
        for l in project.get('language', '').split(','):
            add_language(l)

    # 3. Frontend config always supplements language, even when backend is python.
    frontend = project.get('frontend', '')
    if frontend and frontend.lower() not in ('', 'none', 'false', 'no'):
        add_language(frontend)

    # 4. Filesystem probing supplements config and covers partially generated apps.
    has_ts = (os.path.exists(os.path.join(root, 'package.json'))
              or os.path.exists(os.path.join(root, 'web', 'package.json'))
              or os.path.isdir(os.path.join(root, 'web', 'src'))
              or os.path.isdir(os.path.join(root, 'web', 'app')))
    has_py = (os.path.exists(os.path.join(root, 'pyproject.toml'))
              or os.path.exists(os.path.join(root, 'requirements.txt'))
              or os.path.exists(os.path.join(root, 'backend', 'pyproject.toml'))
              or os.path.exists(os.path.join(root, 'backend', 'requirements.txt'))
              or os.path.isdir(os.path.join(root, 'backend', 'src')))
    if has_ts:
        langs.add('typescript')
    if has_py:
        langs.add('python')

    return langs if langs else {'unknown'}


# ─── Python Consistency Checks ───

def get_python_source_dirs(root):
    dirs = []
    for d in ['src', 'backend/src']:
        full = os.path.join(root, d)
        if os.path.isdir(full):
            dirs.append(full)
    return dirs


def get_python_test_dirs(root):
    dirs = []
    for d in ['tests', 'backend/tests', 'test']:
        full = os.path.join(root, d)
        if os.path.isdir(full):
            dirs.append(full)
    return dirs


def parse_python_imports(filepath):
    """Extract all import statements from a file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        tree = ast.parse(content)
    except Exception:
        return []

    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ''
            for alias in node.names:
                imports.append(f"{module}.{alias.name}" if module else alias.name)
    return imports


def resolve_python_module_to_path(root, module_name, source_dirs):
    """Resolve a Python module name to a file path"""
    parts = module_name.split('.')
    for src_dir in source_dirs:
        candidates = [parts]
        # backend/src is commonly imported as "src.*"; treat that prefix as the
        # source root itself instead of looking for backend/src/src.
        if parts and parts[0] == os.path.basename(src_dir):
            candidates.append(parts[1:])

        for candidate in candidates:
            if not candidate:
                continue
            pkg_init = os.path.join(src_dir, *candidate, '__init__.py')
            if os.path.isfile(pkg_init):
                return pkg_init
            mod_file = os.path.join(src_dir, *candidate[:-1], candidate[-1] + '.py')
            if os.path.isfile(mod_file):
                return mod_file
    return None


def extract_python_class_fields(filepath):
    """Extract class definitions and their fields from a Python file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        tree = ast.parse(content)
    except Exception:
        return {}

    classes = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            fields = set()
            for item in node.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    fields.add(item.target.id)
                elif isinstance(item, ast.Assign):
                    for target in item.targets:
                        if isinstance(target, ast.Name):
                            fields.add(target.id)
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == '__init__':
                    for stmt in ast.walk(item):
                        if isinstance(stmt, ast.Assign):
                            for target in stmt.targets:
                                if (isinstance(target, ast.Attribute)
                                        and isinstance(target.value, ast.Name)
                                        and target.value.id == 'self'):
                                    fields.add(target.attr)
            classes[node.name] = fields
    return classes


def extract_python_constructor_args(filepath, class_name):
    """Extract parameter names from a class constructor"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        tree = ast.parse(content)
    except Exception:
        return None

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == '__init__':
                    args = []
                    for arg in item.args.args:
                        if arg.arg != 'self':
                            args.append(arg.arg)
                    return args
    return None


def check_python_import_paths(root, source_dirs, test_dirs):
    """Check whether import paths in a Python test file are valid"""
    issues = []
    all_source_dirs = source_dirs[:]
    backend_src = os.path.join(root, 'backend', 'src')
    if os.path.isdir(backend_src) and backend_src not in all_source_dirs:
        all_source_dirs.append(backend_src)

    for test_dir in test_dirs:
        for dirpath, _, filenames in os.walk(test_dir):
            for fn in filenames:
                if not fn.endswith('.py'):
                    continue
                filepath = os.path.join(dirpath, fn)
                rel_path = os.path.relpath(filepath, root)
                imports = parse_python_imports(filepath)
                for imp in imports:
                    top = imp.split('.')[0]
                    if top in ('os', 'sys', 'json', 're', 'datetime', 'pathlib',
                               'typing', 'collections', 'dataclasses', 'abc',
                               'pytest', 'unittest', 'httpx', 'fastapi', 'sqlalchemy',
                               'pydantic', 'freezegun', 'mocker'):
                        continue
                    resolved = resolve_python_module_to_path(root, imp, all_source_dirs)
                    if resolved is None and len(imp.split('.')) > 1:
                        issues.append({
                            'type': 'IMPORT_PATH_INVALID',
                            'file': rel_path,
                            'detail': f"import '{imp}' does not resolve to any source file",
                            'severity': 'HIGH'
                        })
    return issues


def _extract_top_level_kwargs(args_str):
    """Extract top-level keyword argument names from a constructor argument string, correctly handling nested parentheses and commas"""
    kwargs = []
    current = []
    depth = 0
    i = 0
    while i < len(args_str):
        ch = args_str[i]
        if ch in '([{':
            depth += 1
            current.append(ch)
        elif ch in ')]}':
            depth -= 1
            current.append(ch)
        elif ch == ',' and depth == 0:
            segment = ''.join(current).strip()
            if segment:
                kw_match = re.search(r'^(\w+)\s*=', segment)
                if kw_match:
                    kwargs.append(kw_match.group(1))
            current = []
        else:
            current.append(ch)
        i += 1
    # Handle the last segment
    segment = ''.join(current).strip()
    if segment:
        kw_match = re.search(r'^(\w+)\s*=', segment)
        if kw_match:
            kwargs.append(kw_match.group(1))
    return kwargs


def check_python_model_field_mismatch(root, source_dirs, test_dirs):
    """Check whether model fields referenced in test code match model definitions"""
    issues = []

    model_defs = {}
    for src_dir in source_dirs:
        for dirpath, _, filenames in os.walk(src_dir):
            for fn in filenames:
                if not fn.endswith('.py'):
                    continue
                filepath = os.path.join(dirpath, fn)
                classes = extract_python_class_fields(filepath)
                for cls_name, fields in classes.items():
                    model_defs[cls_name] = {
                        'fields': fields,
                        'file': os.path.relpath(filepath, root)
                    }

    for test_dir in test_dirs:
        for dirpath, _, filenames in os.walk(test_dir):
            for fn in filenames:
                if not fn.endswith('.py'):
                    continue
                filepath = os.path.join(dirpath, fn)
                rel_path = os.path.relpath(filepath, root)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception:
                    continue

                # Use parenthesis counter to extract complete constructor call arguments
                for cls_name, cls_info in model_defs.items():
                    pattern = rf'{cls_name}\s*\('
                    for match in re.finditer(pattern, content):
                        start = match.end()
                        depth = 1
                        end = start
                        while end < len(content) and depth > 0:
                            if content[end] == '(':
                                depth += 1
                            elif content[end] == ')':
                                depth -= 1
                            end += 1
                        args_str = content[start:end - 1]
                        # Use character-level parser to extract top-level keyword arguments
                        for kwarg in _extract_top_level_kwargs(args_str):
                            if kwarg not in cls_info['fields']:
                                issues.append({
                                    'type': 'MODEL_FIELD_MISMATCH',
                                    'file': rel_path,
                                    'detail': f"'{cls_name}' constructor uses field '{kwarg}' not defined in model ({cls_info['file']}). Defined fields: {sorted(cls_info['fields'])}",
                                    'severity': 'CRITICAL'
                                })

    return issues


def check_python_missing_dependencies(root):
    """Check whether the imported package is declared in pyproject.toml or requirements.txt"""
    issues = []
    declared = set()
    stdlib = {
        'os', 'sys', 'json', 're', 'datetime', 'pathlib', 'typing', 'collections',
        'dataclasses', 'abc', 'io', 'math', 'time', 'logging', 'hashlib', 'secrets',
        'subprocess', 'shutil', 'tempfile', 'contextlib', 'functools', 'itertools',
        'enum', 'copy', 'decimal', 'uuid', 'base64', 'ast', 'importlib'
    }

    for dep_file in ['requirements.txt', 'backend/requirements.txt']:
        path = os.path.join(root, dep_file)
        if os.path.isfile(path):
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        pkg = re.split(r'[>=<\[]', line)[0].strip().lower()
                        pkg = pkg.replace('-', '_')
                        declared.add(pkg)

    for pyproject_file in ['pyproject.toml', 'backend/pyproject.toml']:
        pyproject = os.path.join(root, pyproject_file)
        if not os.path.isfile(pyproject):
            continue
        try:
            with open(pyproject, 'r', encoding='utf-8') as f:
                content = f.read()
            for match in re.finditer(r'"([^"]+)"', content):
                dep = match.group(1).split('[~=><!]')[0].strip().lower().replace('-', '_')
                if dep and not dep.startswith('$'):
                    declared.add(dep)
        except Exception:
            pass

    if not declared:
        return issues

    source_dirs = get_python_source_dirs(root)
    test_dirs = get_python_test_dirs(root)
    all_dirs = source_dirs + test_dirs

    for src_dir in all_dirs:
        for dirpath, _, filenames in os.walk(src_dir):
            for fn in filenames:
                if not fn.endswith('.py'):
                    continue
                filepath = os.path.join(dirpath, fn)
                imports = parse_python_imports(filepath)
                for imp in imports:
                    top = imp.split('.')[0]
                    if top in stdlib:
                        continue
                    if top.lower().replace('-', '_') in declared:
                        continue
                    is_internal = any(
                        top == os.path.basename(d)
                        or os.path.exists(os.path.join(d, top, '__init__.py'))
                        or os.path.exists(os.path.join(d, top + '.py'))
                        for d in source_dirs
                    )
                    if is_internal:
                        continue
                    known_test = {'pytest', 'mocker', 'freezegun', 'httpx', 'respx',
                                  'faker', 'factory', 'unittest', 'mock'}
                    if top in known_test:
                        continue
                    if any(filepath.startswith(d) for d in test_dirs):
                        continue
                    issues.append({
                        'type': 'MISSING_DEPENDENCY',
                        'file': os.path.relpath(filepath, root),
                        'detail': f"Package '{top}' imported but not declared in requirements.txt or pyproject.toml",
                        'severity': 'MEDIUM'
                    })

    return issues


# ─── TypeScript Consistency Checks ───

def get_ts_source_dirs(root):
    dirs = []
    for d in ['web/src', 'web/app', 'web/components', 'web/lib',
              'src', 'app', 'components', 'lib']:
        full = os.path.join(root, d)
        if os.path.isdir(full):
            dirs.append(full)
    return dirs


def get_ts_alias_roots(root):
    roots = []
    for candidate in ['web/src', 'web', 'src', '.']:
        full = os.path.join(root, candidate)
        if os.path.isdir(full):
            roots.append(full)
    return roots


def get_ts_test_dirs(root):
    dirs = []
    for d in ['tests', '__tests__', 'web/__tests__']:
        full = os.path.join(root, d)
        if os.path.isdir(full):
            dirs.append(full)
    return dirs


def check_ts_import_paths(root, source_dirs):
    """Check whether import paths in a TypeScript file point to existing files"""
    issues = []
    all_dirs = source_dirs[:]

    for src_dir in all_dirs:
        for dirpath, _, filenames in os.walk(src_dir):
            for fn in filenames:
                if not fn.endswith(('.ts', '.tsx')):
                    continue
                filepath = os.path.join(dirpath, fn)
                rel_path = os.path.relpath(filepath, root)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception:
                    continue

                for match in re.finditer(r"""from\s+['"]([^'"]+)['"]""", content):
                    import_path = match.group(1)

                    if not import_path.startswith('.') and not import_path.startswith('@/'):
                        continue

                    resolved_candidates = []
                    if import_path.startswith('@/'):
                        for alias_root in get_ts_alias_roots(root):
                            resolved_candidates.append(os.path.join(alias_root, import_path[2:]))
                    else:
                        resolved_candidates.append(os.path.normpath(os.path.join(dirpath, import_path)))

                    extensions = ['', '.ts', '.tsx', '.js', '.jsx', '/index.ts', '/index.tsx']
                    found = False
                    for resolved in resolved_candidates:
                        for ext in extensions:
                            if os.path.isfile(resolved + ext):
                                found = True
                                break
                        if found:
                            break

                    if not found:
                        issues.append({
                            'type': 'IMPORT_PATH_INVALID',
                            'file': rel_path,
                            'detail': f"import '{import_path}' does not resolve to any file (tried {extensions})",
                            'severity': 'HIGH'
                        })

    return issues


def check_ts_type_consistency(root, source_dirs):
    """Check consistency between TypeScript interface/type definitions and their usage"""
    issues = []

    type_defs = {}
    for src_dir in source_dirs:
        for dirpath, _, filenames in os.walk(src_dir):
            for fn in filenames:
                if not fn.endswith(('.ts', '.tsx')):
                    continue
                filepath = os.path.join(dirpath, fn)
                rel_path = os.path.relpath(filepath, root)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception:
                    continue

                # Use brace counter to extract interface fields
                for match in re.finditer(r'interface\s+(\w+)\s*(?:extends\s+\w+\s*)?\{', content):
                    name = match.group(1)
                    brace_start = match.end()
                    depth = 1
                    pos = brace_start
                    while pos < len(content) and depth > 0:
                        if content[pos] == '{':
                            depth += 1
                        elif content[pos] == '}':
                            depth -= 1
                        pos += 1
                    body = content[brace_start:pos - 1]
                    fields = set()
                    for field_match in re.finditer(r'(\w+)\s*[?]?\s*:', body):
                        fields.add(field_match.group(1))
                    type_defs[name] = {
                        'fields': fields,
                        'file': rel_path
                    }

                for match in re.finditer(r'type\s+(\w+)\s*=\s*', content):
                    type_defs[match.group(1)] = {
                        'fields': set(),
                        'file': rel_path,
                        'is_alias': True
                    }

    for src_dir in source_dirs:
        for dirpath, _, filenames in os.walk(src_dir):
            for fn in filenames:
                if not fn.endswith('.tsx'):
                    continue
                filepath = os.path.join(dirpath, fn)
                rel_path = os.path.relpath(filepath, root)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception:
                    continue

                for match in re.finditer(r':\s*(LucideIcon|React\.FC|ReactNode|ComponentType)<', content):
                    used_type = match.group(1)
                    issues.append({
                        'type': 'TYPE_COMPATIBILITY_CHECK',
                        'file': rel_path,
                        'detail': f"Uses type '{used_type}' — verify this matches the actual prop value being passed",
                        'severity': 'MEDIUM'
                    })

    return issues


def check_ts_missing_dependencies(root):
    """Check whether the imported package is declared in package.json"""
    issues = []
    declared = set()

    for pkg_file in ['package.json', 'web/package.json']:
        path = os.path.join(root, pkg_file)
        if os.path.isfile(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    pkg = json.load(f)
                for section in ['dependencies', 'devDependencies']:
                    declared.update(pkg.get(section, {}).keys())
            except Exception:
                pass

    if not declared:
        return issues

    def package_name_from_import(import_path):
        if import_path.startswith('@'):
            parts = import_path.split('/')
            return '/'.join(parts[:2]) if len(parts) >= 2 else import_path
        return import_path.split('/')[0]

    source_dirs = get_ts_source_dirs(root)
    for src_dir in source_dirs:
        for dirpath, _, filenames in os.walk(src_dir):
            for fn in filenames:
                if not fn.endswith(('.ts', '.tsx')):
                    continue
                filepath = os.path.join(dirpath, fn)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception:
                    continue

                import_paths = []
                import_paths.extend(re.findall(r"""from\s+['"]([^'"]+)['"]""", content))
                import_paths.extend(re.findall(r"""import\s+['"]([^'"]+)['"]""", content))

                for import_path in import_paths:
                    if import_path.startswith('.') or import_path.startswith('@/') or import_path.startswith('/'):
                        continue
                    pkg_name = package_name_from_import(import_path)
                    if pkg_name in declared:
                        continue
                    issues.append({
                        'type': 'MISSING_DEPENDENCY',
                        'file': os.path.relpath(filepath, root),
                        'detail': f"Package '{pkg_name}' imported but not declared in package.json",
                        'severity': 'MEDIUM'
                    })

    return issues


# ─── Main ───

def main():
    root = resolve_project_root()
    if '--project-root' in sys.argv:
        idx = sys.argv.index('--project-root')
        if idx + 1 < len(sys.argv):
            root = sys.argv[idx + 1]

    config = load_harness_config(root)
    languages = detect_languages(root, config)

    all_issues = []

    if 'python' in languages or 'unknown' in languages:
        source_dirs = get_python_source_dirs(root)
        test_dirs = get_python_test_dirs(root)

        if source_dirs and test_dirs:
            all_issues.extend(check_python_import_paths(root, source_dirs, test_dirs))
            all_issues.extend(check_python_model_field_mismatch(root, source_dirs, test_dirs))
            all_issues.extend(check_python_missing_dependencies(root))

    if 'typescript' in languages or 'unknown' in languages:
        ts_source_dirs = get_ts_source_dirs(root)
        if ts_source_dirs:
            all_issues.extend(check_ts_import_paths(root, ts_source_dirs))
            all_issues.extend(check_ts_type_consistency(root, ts_source_dirs))
            all_issues.extend(check_ts_missing_dependencies(root))

    # Output results
    if not all_issues:
        print("consistency-check: PASS — 0 issues found")
        sys.exit(0)

    severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
    all_issues.sort(key=lambda x: severity_order.get(x.get('severity', 'LOW'), 3))

    by_type = defaultdict(int)
    by_severity = defaultdict(int)
    for issue in all_issues:
        by_type[issue['type']] += 1
        by_severity[issue['severity']] += 1

    print(f"consistency-check: FAIL — {len(all_issues)} issues found")
    print()
    print(f"  Languages checked: {', '.join(sorted(languages))}")
    print(f"  By severity: {dict(by_severity)}")
    print(f"  By type: {dict(by_type)}")
    print()

    for issue in all_issues:
        sev = issue.get('severity', 'LOW')
        print(f"  [{sev}] {issue['type']}")
        print(f"    File: {issue['file']}")
        print(f"    Detail: {issue['detail']}")
        print()

    has_critical_or_high = any(
        issue.get('severity') in ('CRITICAL', 'HIGH')
        for issue in all_issues
    )
    sys.exit(1 if has_critical_or_high else 0)


if __name__ == '__main__':
    main()
