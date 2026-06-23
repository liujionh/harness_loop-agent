"""validate-feature-write.py — feature_list.json 写入守卫

由 Claude Code PreToolUse 钩子触发(Write|Edit 工具)
目的: 检查对 feature_list.json 的写入是否仅修改 passes 与 notes 字段
违规时: 输出错误并 exit(1) 阻止操作
"""
import sys, json, os, signal, atexit

# Windows 管道保护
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

ALLOWED_FEATURE_FIELDS = {'passes', 'notes'}

def is_feature_list_path(file_path, project_dir):
    if not file_path:
        return False
    candidate = file_path
    if not os.path.isabs(candidate):
        candidate = os.path.join(project_dir, candidate)
    try:
        rel = os.path.relpath(os.path.normpath(candidate), project_dir)
    except ValueError:
        return False
    return rel.replace(os.sep, '/') == '.harness/feature_list.json'

def load_json_text(text):
    try:
        return json.loads(text)
    except Exception:
        return None

def block(message):
    print(f'[Harness BLOCKED] {message}', file=sys.stderr)
    sys.exit(1)

def validate_feature_list_shape(data):
    if not isinstance(data, dict):
        block('feature_list.json 必须是 JSON 对象。')
    features = data.get('features')
    if not isinstance(features, list):
        block('feature_list.json 必须包含 features 数组。')
    for i, feature in enumerate(features):
        if not isinstance(feature, dict):
            block(f'feature[{i}] 必须是 JSON 对象。')
        for required in ('id', 'feature', 'test_steps', 'passes', 'priority', 'depends_on', 'notes'):
            if required not in feature:
                block(f'feature[{i}] 缺少必填字段: {required}')

def validate_only_passes_notes_changed(existing, proposed):
    if not isinstance(existing, dict) or not isinstance(proposed, dict):
        block('feature_list.json 必须是 JSON 对象。')

    old_features = existing.get('features')
    new_features = proposed.get('features')
    if not isinstance(old_features, list) or not isinstance(new_features, list):
        block('feature_list.json 必须包含 features 数组。')

    old_top = {k: v for k, v in existing.items() if k != 'features'}
    new_top = {k: v for k, v in proposed.items() if k != 'features'}
    if old_top != new_top:
        block('不允许修改 feature_list.json 的顶层字段。coder 只能修改 feature 的 passes 和 notes。')

    if len(old_features) != len(new_features):
        block('不允许新增或删除 feature。只有 harness-initializer 才能修改 features 结构。')

    for i, (old_f, new_f) in enumerate(zip(old_features, new_features)):
        if not isinstance(old_f, dict) or not isinstance(new_f, dict):
            block(f'feature[{i}] 必须是 JSON 对象。')

        old_id = old_f.get('id', f'feature[{i}]')
        if old_f.keys() != new_f.keys():
            block(f'不允许修改 {old_id} 的字段集合。coder 只能修改 passes 和 notes。')

        for field in old_f:
            if field in ALLOWED_FEATURE_FIELDS:
                continue
            if old_f.get(field) != new_f.get(field):
                block(f'不允许修改 {old_id}.{field}。coder 只能修改 passes 和 notes。')

def main():
    try:
        raw = sys.stdin.read()
    except Exception as e:
        print(f'[validate-feature-write] stdin 读取错误: {e}', file=sys.stderr)
        sys.exit(0)

    if not raw:
        sys.exit(0)

    # 解析钩子输入
    try:
        data = json.loads(raw)
    except Exception:
        sys.exit(0)

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    tool_input = data.get('tool_input', {})
    file_path = tool_input.get('file_path', '') or tool_input.get('path', '')

    if not is_feature_list_path(file_path, project_dir):
        sys.exit(0)

    # 检查现存的 feature_list.json 是否存在
    fl_path = os.path.join(project_dir, '.harness', 'feature_list.json')

    if not os.path.exists(fl_path):
        # 首次创建 feature_list.json 时也必须是有效的任务列表。
        if 'content' in tool_input:
            proposed = load_json_text(tool_input['content'])
            if proposed is None:
                block('feature_list.json 首次创建的内容不是有效的 JSON。')
            validate_feature_list_shape(proposed)
        sys.exit(0)

    try:
        with open(fl_path, 'r', encoding='utf-8') as f:
            existing_text = f.read()
            existing = json.loads(existing_text)
    except Exception:
        # 无法读取现有来源时, 不进行不可靠的阻塞。
        sys.exit(0)

    proposed_text = None
    if 'content' in tool_input:
        proposed_text = tool_input['content']
    elif 'new_string' in tool_input:
        old_str = tool_input.get('old_string', '')
        new_str = tool_input['new_string']
        if not old_str:
            block('编辑 feature_list.json 需要 old_string 以校验变更范围。')
        if old_str not in existing_text:
            block('在 feature_list.json 中未找到 old_string, 无法校验变更范围。')
        proposed_text = existing_text.replace(old_str, new_str, 1)
    else:
        sys.exit(0)

    proposed = load_json_text(proposed_text)
    if proposed is None:
        block('修改后的 feature_list.json 不是有效的 JSON。')

    validate_only_passes_notes_changed(existing, proposed)
    sys.exit(0)

if __name__ == '__main__':
    main()
