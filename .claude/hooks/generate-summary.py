"""generate-summary.py — 生成最终 summary.md
用法: python .claude/hooks/generate-summary.py <change-dir> <feature-ids> <review-verdict> <verify-verdict>
"""
import sys, os
from datetime import datetime, timezone

def stage_status(verdict):
    if verdict in ('APPROVED', 'PASS', 'true', 'yes'):
        return '已通过'
    if verdict in ('NEEDS_CHANGES', 'FAIL', 'false', 'no'):
        return '失败'
    return '待处理'

def main():
    if len(sys.argv) < 2:
        print('用法: generate-summary.py <change-dir> [feature-ids] [review-verdict] [verify-verdict]', file=sys.stderr)
        sys.exit(1)

    change_dir = sys.argv[1]
    feature_ids = sys.argv[2] if len(sys.argv) > 2 else ''
    review_verdict = sys.argv[3] if len(sys.argv) > 3 else 'PENDING'
    verify_verdict = sys.argv[4] if len(sys.argv) > 4 else 'PENDING'

    if not os.path.isdir(change_dir):
        print(f'错误: 目录不存在 {change_dir}', file=sys.stderr)
        sys.exit(1)

    summary_file = os.path.join(change_dir, 'summary.md')
    date_str = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

    # 读取项目名称
    project_name = '未命名'
    spec_path = os.path.join(change_dir, 'analysis', 'spec.md')
    if os.path.isfile(spec_path):
        try:
            with open(spec_path, 'r', encoding='utf-8') as f:
                first_line = f.readline().strip()
            if first_line.startswith('# '):
                project_name = first_line[2:]
        except Exception:
            pass

    dir_name = os.path.basename(change_dir)
    dir_type = dir_name.split('-')[0] if '-' in dir_name else ''

    features_list = ''
    if feature_ids:
        for fid in feature_ids.split(','):
            if fid.strip():
                features_list += f'- {fid.strip()} 已通过\n'

    status = '已完成' if verify_verdict == 'PASS' else '进行中'

    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(f"""# 变更摘要: {project_name}

## 基本信息
- 类型: {dir_type}
- 最后更新: {date_str}
- 状态: {status}

## 阶段状态
| 阶段 | 状态 | 评审轮次 | 备注 |
|-------|--------|---------------|-------|
| 需求分析 | 已通过 | 1 轮 | - |
| 编码实现 | {'已通过' if os.path.isdir(os.path.join(change_dir, 'coding')) else '待处理'} | - | - |
| 评审检查 | {stage_status(review_verdict)} | 1 轮 | {review_verdict} |
| 验证通过 | {stage_status(verify_verdict)} | - | {verify_verdict} |
| 交付确认 | 待处理 | - | 等待用户 |

## 涉及功能
{features_list if features_list else '(无)'}

## 关键决策
(由 harness-owner Agent 在交付阶段填写)
""")

    print(summary_file)

if __name__ == '__main__':
    main()
