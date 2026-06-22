"""validate-feature-write.py — feature_list.json Write Guardian

Triggered by Claude Code PreToolUse hook (Write|Edit tools)
Purpose: Check if writes to feature_list.json only modify passes and notes fields
On violation: output error and exit(1) to block operation
"""
import sys, json, os, signal, atexit

# Windows pipe protection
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
        block('feature_list.json must be a JSON object.')
    features = data.get('features')
    if not isinstance(features, list):
        block('feature_list.json must contain features array.')
    for i, feature in enumerate(features):
        if not isinstance(feature, dict):
            block(f'feature[{i}] must be a JSON object.')
        for required in ('id', 'feature', 'test_steps', 'passes', 'priority', 'depends_on', 'notes'):
            if required not in feature:
                block(f'feature[{i}] missing required field: {required}')

def validate_only_passes_notes_changed(existing, proposed):
    if not isinstance(existing, dict) or not isinstance(proposed, dict):
        block('feature_list.json must be a JSON object.')

    old_features = existing.get('features')
    new_features = proposed.get('features')
    if not isinstance(old_features, list) or not isinstance(new_features, list):
        block('feature_list.json must contain features array.')

    old_top = {k: v for k, v in existing.items() if k != 'features'}
    new_top = {k: v for k, v in proposed.items() if k != 'features'}
    if old_top != new_top:
        block('Modifying feature_list.json top-level fields is not allowed. coder can only modify feature passes and notes.')

    if len(old_features) != len(new_features):
        block('Adding or removing features is not allowed. Only harness-initializer can modify features structure.')

    for i, (old_f, new_f) in enumerate(zip(old_features, new_features)):
        if not isinstance(old_f, dict) or not isinstance(new_f, dict):
            block(f'feature[{i}] must be a JSON object.')

        old_id = old_f.get('id', f'feature[{i}]')
        if old_f.keys() != new_f.keys():
            block(f'Modifying {old_id} field set is not allowed. coder can only modify passes and notes.')

        for field in old_f:
            if field in ALLOWED_FEATURE_FIELDS:
                continue
            if old_f.get(field) != new_f.get(field):
                block(f'Modifying {old_id}.{field} is not allowed. coder can only modify passes and notes.')

def main():
    try:
        raw = sys.stdin.read()
    except Exception as e:
        print(f'[validate-feature-write] stdin read error: {e}', file=sys.stderr)
        sys.exit(0)

    if not raw:
        sys.exit(0)

    # Parse hook input
    try:
        data = json.loads(raw)
    except Exception:
        sys.exit(0)

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    tool_input = data.get('tool_input', {})
    file_path = tool_input.get('file_path', '') or tool_input.get('path', '')

    if not is_feature_list_path(file_path, project_dir):
        sys.exit(0)

    # Check if existing feature_list.json exists
    fl_path = os.path.join(project_dir, '.harness', 'feature_list.json')

    if not os.path.exists(fl_path):
        # First creation of feature_list.json must also be a valid task list.
        if 'content' in tool_input:
            proposed = load_json_text(tool_input['content'])
            if proposed is None:
                block('feature_list.json first creation content is not valid JSON.')
            validate_feature_list_shape(proposed)
        sys.exit(0)

    try:
        with open(fl_path, 'r', encoding='utf-8') as f:
            existing_text = f.read()
            existing = json.loads(existing_text)
    except Exception:
        # When unable to read existing source, don't block unreliably.
        sys.exit(0)

    proposed_text = None
    if 'content' in tool_input:
        proposed_text = tool_input['content']
    elif 'new_string' in tool_input:
        old_str = tool_input.get('old_string', '')
        new_str = tool_input['new_string']
        if not old_str:
            block('Editing feature_list.json requires old_string to verify change scope.')
        if old_str not in existing_text:
            block('old_string not found in feature_list.json, cannot verify change scope.')
        proposed_text = existing_text.replace(old_str, new_str, 1)
    else:
        sys.exit(0)

    proposed = load_json_text(proposed_text)
    if proposed is None:
        block('feature_list.json after modification is not valid JSON.')

    validate_only_passes_notes_changed(existing, proposed)
    sys.exit(0)

if __name__ == '__main__':
    main()
