"""validate-feature-list.py — feature_list.json 版本控制校验

校验 feature_list.json 的修改合法性：
1. JSON schema 合法性
2. _immutable_fields 字段保护
3. --strict 模式：只允许修改 passes 和 notes 字段
4. 返回结构化校验结果

用法: python .claude/scripts/validate-feature-list.py [--strict] [--baseline FILE]
退出码: 0 = PASS, 1 = FAIL, 2 = 配置错误
"""

import sys
import os
import json
import argparse
from pathlib import Path
from typing import Any, Dict, List, Set


def resolve_project_root():
    """通过 git rev-parse 定位项目根目录"""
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


def load_schema(root: Path) -> dict:
    """加载 feature_list.schema.json"""
    schema_path = root / '.claude' / 'scripts' / 'feature_list.schema.json'
    if not schema_path.exists():
        return None

    try:
        with open(schema_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"ERROR: 无法加载 schema 文件 {schema_path}: {e}", file=sys.stderr)
        sys.exit(2)


def validate_json_schema(data: dict, schema: dict) -> List[dict]:
    """基础 JSON schema 校验（简化版，核心校验结构完整性）"""
    issues = []

    # 检查必需的顶层字段
    required_top_level = ['version', 'project', 'features']
    for field in required_top_level:
        if field not in data:
            issues.append({
                'type': 'SCHEMA_VIOLATION',
                'severity': 'CRITICAL',
                'detail': f"缺少顶层必需字段: {field}"
            })

    # 检查 version 类型
    if 'version' in data and not isinstance(data['version'], int):
        issues.append({
            'type': 'SCHEMA_VIOLATION',
            'severity': 'CRITICAL',
            'detail': "version 字段必须是整数"
        })

    # 检查 project 对象
    if 'project' in data and not isinstance(data['project'], dict):
        issues.append({
            'type': 'SCHEMA_VIOLATION',
            'severity': 'CRITICAL',
            'detail': "project 字段必须是对象"
        })

    # 检查 features 数组
    if 'features' in data:
        if not isinstance(data['features'], list):
            issues.append({
                'type': 'SCHEMA_VIOLATION',
                'severity': 'CRITICAL',
                'detail': "features 字段必须是数组"
            })
        else:
            # 校验每个 feature 对象
            feature_required = ['id', 'description', 'passes', 'depends_on', 'updated_at']
            immutable_fields = ['id', 'description', 'depends_on']

            for idx, feature in enumerate(data['features']):
                if not isinstance(feature, dict):
                    issues.append({
                        'type': 'SCHEMA_VIOLATION',
                        'severity': 'CRITICAL',
                        'detail': f"features[{idx}] 不是对象类型"
                    })
                    continue

                # 检查必需字段
                for field in feature_required:
                    if field not in feature:
                        issues.append({
                            'type': 'SCHEMA_VIOLATION',
                            'severity': 'CRITICAL',
                            'detail': f"features[{idx}] 缺少必需字段: {field}"
                        })

                # 检查类型
                if 'id' in feature and not isinstance(feature['id'], str):
                    issues.append({
                        'type': 'SCHEMA_VIOLATION',
                        'severity': 'CRITICAL',
                        'detail': f"features[{idx}].id 必须是字符串"
                    })

                if 'passes' in feature and not isinstance(feature['passes'], bool):
                    issues.append({
                        'type': 'SCHEMA_VIOLATION',
                        'severity': 'CRITICAL',
                        'detail': f"features[{idx}].passes 必须是布尔值"
                    })

                if 'depends_on' in feature:
                    if not isinstance(feature['depends_on'], list):
                        issues.append({
                            'type': 'SCHEMA_VIOLATION',
                            'severity': 'CRITICAL',
                            'detail': f"features[{idx}].depends_on 必须是数组"
                        })
                    elif not all(isinstance(dep, str) for dep in feature['depends_on']):
                        issues.append({
                            'type': 'SCHEMA_VIOLATION',
                            'severity': 'CRITICAL',
                            'detail': f"features[{idx}].depends_on 元素必须都是字符串"
                        })

                if 'test_steps' in feature and not isinstance(feature.get('test_steps'), list):
                    issues.append({
                        'type': 'SCHEMA_VIOLATION',
                        'severity': 'CRITICAL',
                        'detail': f"features[{idx}].test_steps 必须是数组"
                    })

    return issues


def extract_immutable_fields(schema: dict) -> Set[str]:
    """从 schema 提取 _immutable_fields"""
    if not schema:
        return {'id', 'description', 'depends_on', 'updated_at'}

    return set(schema.get('_immutable_fields', ['id', 'description', 'depends_on', 'updated_at']))


def compare_feature_lists(current: dict, baseline: dict, immutable_fields: Set[str], strict: bool) -> List[dict]:
    """对比当前和基线 feature_list.json，检测非法修改"""
    issues = []

    # 构建 feature ID 到 feature 的映射
    current_features = {f['id']: f for f in current.get('features', [])}
    baseline_features = {f['id']: f for f in baseline.get('features', [])}

    # 检查删除的 feature
    for feature_id in baseline_features:
        if feature_id not in current_features:
            issues.append({
                'type': 'FEATURE_DELETED',
                'severity': 'CRITICAL',
                'detail': f"功能 '{feature_id}' 被删除",
                'feature_id': feature_id
            })

    # 检查新增的 feature
    for feature_id in current_features:
        if feature_id not in baseline_features:
            issues.append({
                'type': 'FEATURE_ADDED',
                'severity': 'HIGH' if strict else 'MEDIUM',
                'detail': f"功能 '{feature_id}' 被新增（仅允许通过 /harness-analyze 或 /harness-init 添加）",
                'feature_id': feature_id
            })

    # 检查每个 feature 的修改
    for feature_id in baseline_features:
        if feature_id not in current_features:
            continue

        baseline_feat = baseline_features[feature_id]
        current_feat = current_features[feature_id]

        for field in immutable_fields:
            if field in baseline_feat and field in current_feat:
                if baseline_feat[field] != current_feat[field]:
                    issues.append({
                        'type': 'IMMUTABLE_FIELD_MODIFIED',
                        'severity': 'CRITICAL',
                        'detail': f"功能 '{feature_id}' 的不可变字段 '{field}' 被修改: {baseline_feat[field]} → {current_feat[field]}",
                        'feature_id': feature_id,
                        'field': field,
                        'old_value': baseline_feat[field],
                        'new_value': current_feat[field]
                    })

        # strict 模式：只允许修改 passes 和 notes
        if strict:
            for field in current_feat:
                if field in ['passes', 'notes', 'updated_at']:
                    continue
                if field not in baseline_feat:
                    issues.append({
                        'type': 'UNAUTHORIZED_FIELD',
                        'severity': 'HIGH',
                        'detail': f"功能 '{feature_id}' 在 strict 模式下新增了字段 '{field}'",
                        'feature_id': feature_id,
                        'field': field
                    })
                elif current_feat[field] != baseline_feat[field]:
                    issues.append({
                        'type': 'UNAUTHORIZED_MODIFICATION',
                        'severity': 'HIGH',
                        'detail': f"功能 '{feature_id}' 在 strict 模式下修改了非允许字段 '{field}'",
                        'feature_id': feature_id,
                        'field': field
                    })

    return issues


def main():
    parser = argparse.ArgumentParser(description='校验 feature_list.json 的修改合法性')
    parser.add_argument('--strict', action='store_true', help='strict 模式：只允许修改 passes 和 notes 字段')
    parser.add_argument('--baseline', help='基线文件路径（默认为 .harness/feature_list.json 的原始内容）')
    parser.add_argument('--current', help='当前文件路径（默认为 .harness/feature_list.json）')
    args = parser.parse_args()

    root = Path(resolve_project_root())
    current_path = Path(args.current) if args.current else root / '.harness' / 'feature_list.json'

    # 加载当前文件
    if not current_path.exists():
        print(f"ERROR: 当前文件不存在: {current_path}", file=sys.stderr)
        sys.exit(2)

    try:
        with open(current_path, 'r', encoding='utf-8') as f:
            current_data = json.load(f)
    except Exception as e:
        print(f"ERROR: 无法解析当前文件: {e}", file=sys.stderr)
        sys.exit(2)

    # 加载 schema
    schema = load_schema(root)

    # 校验 JSON schema
    schema_issues = validate_json_schema(current_data, schema)

    # 提取不可变字段
    immutable_fields = extract_immutable_fields(schema)

    # 如果提供了 baseline，进行对比校验
    comparison_issues = []
    if args.baseline:
        baseline_path = Path(args.baseline)
        if not baseline_path.exists():
            print(f"ERROR: 基线文件不存在: {baseline_path}", file=sys.stderr)
            sys.exit(2)

        try:
            with open(baseline_path, 'r', encoding='utf-8') as f:
                baseline_data = json.load(f)
        except Exception as e:
            print(f"ERROR: 无法解析基线文件: {e}", file=sys.stderr)
            sys.exit(2)

        comparison_issues = compare_feature_lists(current_data, baseline_data, immutable_fields, args.strict)

    # 合并所有问题
    all_issues = schema_issues + comparison_issues

    # 输出结果
    if not all_issues:
        print("validate-feature-list: PASS — 校验通过")
        if args.strict:
            print("  模式: strict（只允许修改 passes 和 notes）")
        sys.exit(0)

    # 按严重级别排序
    severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
    all_issues.sort(key=lambda x: severity_order.get(x.get('severity', 'LOW'), 3))

    # 统计
    by_type = {}
    by_severity = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
    for issue in all_issues:
        issue_type = issue['type']
        by_type[issue_type] = by_type.get(issue_type, 0) + 1
        severity = issue.get('severity', 'LOW')
        by_severity[severity] = by_severity.get(severity, 0) + 1

    print(f"validate-feature-list: FAIL — 发现 {len(all_issues)} 个问题")
    print()
    if args.strict:
        print("  模式: strict（只允许修改 passes 和 notes）")
    print(f"  按严重级别: {by_severity}")
    print(f"  按类型: {by_type}")
    print()

    # 输出详情
    for issue in all_issues:
        sev = issue.get('severity', 'LOW')
        print(f"  [{sev}] {issue['type']}")
        print(f"    详情: {issue['detail']}")
        if 'feature_id' in issue:
            print(f"    功能 ID: {issue['feature_id']}")
        if 'field' in issue:
            print(f"    字段: {issue['field']}")
        print()

    # 如果存在 CRITICAL 或 HIGH，退出码为 1
    has_critical_or_high = any(
        issue.get('severity') in ('CRITICAL', 'HIGH')
        for issue in all_issues
    )
    sys.exit(1 if has_critical_or_high else 0)


if __name__ == '__main__':
    main()