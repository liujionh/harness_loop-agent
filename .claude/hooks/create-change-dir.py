"""create-change-dir.py — 变更目录自动创建
用法: python .claude/hooks/create-change-dir.py <type> <name>
示例: python .claude/hooks/create-change-dir.py feat user-auth
"""
import sys, os
from datetime import datetime, timezone

def _sanitize_path_component(value: str) -> str:
    """对路径组件进行清洗以防止路径穿越"""
    import re
    value = os.path.basename(value)
    value = re.sub(r'[^\w\-.]', '-', value)
    return value.strip('-') or 'unnamed'


def main():
    if len(sys.argv) < 3:
        print('用法: create-change-dir.py <type> <name>', file=sys.stderr)
        sys.exit(1)

    change_type = _sanitize_path_component(sys.argv[1])
    name = _sanitize_path_component(sys.argv[2])
    date_str = datetime.now(timezone.utc).strftime('%Y%m%d')

    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    change_dir = os.path.join(project_dir, '.harness', 'changes', f'{change_type}-{name}-{date_str}')

    if os.path.isdir(change_dir):
        print(change_dir)
        return

    for sub in ['analysis', 'coding', 'review', 'verification']:
        os.makedirs(os.path.join(change_dir, sub), exist_ok=True)

    summary_path = os.path.join(change_dir, 'summary.md')
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(f"""# 变更摘要: {name}

## 基本信息
- 类型: {change_type}
- 创建时间: {date_str}
- 状态: 进行中

## 阶段状态
| 阶段 | 状态 | 评审轮次 | 备注 |
|-------|--------|---------------|-------|
| 需求分析 | 待处理 | - | - |
| 编码实现 | 待处理 | - | - |
| 评审检查 | 待处理 | - | - |
| 验证通过 | 待处理 | - | - |
| 交付确认 | 待处理 | - | - |

## 涉及功能
(由 Agent 填写)

## 关键决策
(由 Agent 填写)
""")

    print(change_dir)

if __name__ == '__main__':
    main()
