#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Loop runs JSONL validator.

对照 .harness/loop.md §9 schema,机械化校验 .harness/loop/loop-runs.jsonl 字段完整性。

用法:
    python .claude/scripts/loop-runs-validate.py

退出码:
    0 = 全部通过
    1 = 有错误(JSON 不合法 / 缺字段 / 枚举越界)

为何需要这个脚本:
    loop.md §9 原本声明用 jq 校验,但部分环境(最小化 Windows、某些容器)无 jq,
    所以提供 Python 备用版本,确保 verifier 在任何环境都能机械化校验。
"""

import json
import os
import sys

REQUIRED_FIELDS = [
    'run_id', 'pattern', 'duration_s', 'items_found',
    'actions_taken', 'escalations', 'tokens_estimate',
    'readiness_score', 'outcome', 'trigger_source',
]
OUTCOME_ENUM = {'report-only', 'fix-proposed', 'escalated', 'no-op', 'budget-exceeded'}
SOURCE_ENUM = {'manual', 'scheduled', 'autopilot'}

DEFAULT_PATH = '.harness/loop/loop-runs.jsonl'


def validate(path: str = DEFAULT_PATH) -> int:
    if not os.path.exists(path):
        print(f'PASS: {path} 不存在(尚未有 loop 运行,免校验)')
        return 0

    errors = []
    total = 0
    with open(path, 'r', encoding='utf-8') as f:
        for i, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            total += 1
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f'[line {i}] JSON 不合法: {e}')
                continue
            missing = [k for k in REQUIRED_FIELDS if k not in obj]
            if missing:
                errors.append(f'[line {i}] 缺字段: {missing}')
            if obj.get('outcome') not in OUTCOME_ENUM:
                errors.append(f'[line {i}] outcome 不在枚举内: {obj.get("outcome")}')
            if obj.get('trigger_source') not in SOURCE_ENUM:
                errors.append(f'[line {i}] trigger_source 不在枚举内: {obj.get("trigger_source")}')

    if errors:
        for e in errors:
            print(f'FAIL: {e}')
        print(f'\n共 {len(errors)} 个错误 / {total} 条记录')
        return 1
    print(f'PASS: 全部 {total} 条记录字段完整、枚举合法')
    return 0


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH
    sys.exit(validate(path))
