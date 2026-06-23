#!/usr/bin/env python3
"""
trajectory.py — 结构化轨迹记录模块

每次 autopilot 执行都会把每个功能/质量门禁/轮次的结构化事件记录到 JSONL 文件中。
供基准测试运行器和后续分析使用。

用法(作为模块导入):
    from trajectory import Trajectory

    traj = Trajectory(".harness/trajectories/run-20260519.jsonl")
    traj.event(feature="F003", agent="coder", gate="typecheck", status="fail",
               error_summary="TS2304: Cannot find name 'x'", fix_round=1, duration_sec=120)
    traj.summary(success=True, total_duration_sec=1800, features_completed=12)

用法(CLI 轨迹查看器):
    python .claude/scripts/trajectory.py show .harness/trajectories/run-20260519.jsonl
    python .claude/scripts/trajectory.py stats .harness/trajectories/
"""
import json
import os
import sys
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class Trajectory:
    """只追加写入的结构化轨迹记录器。"""

    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._run_id = self.path.stem

    def _write(self, record: dict):
        record["_ts"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        record["_run"] = self._run_id
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def event(
        self,
        feature: str,
        agent: str,
        gate: str,
        status: str,
        error_summary: str = "",
        fix_round: int = 0,
        duration_sec: float = 0,
        extra: Optional[dict] = None,
    ):
        """记录单个质量门禁事件。"""
        record = {
            "type": "event",
            "feature": feature,
            "agent": agent,
            "gate": gate,
            "status": status,
            "error_summary": error_summary,
            "fix_round": fix_round,
            "duration_sec": round(duration_sec, 1),
        }
        if extra:
            record.update(extra)
        self._write(record)

    def summary(
        self,
        success: bool,
        total_duration_sec: float = 0,
        features_completed: int = 0,
        features_total: int = 0,
        failed_gates: Optional[list] = None,
        fix_rounds_total: int = 0,
        human_interventions: int = 0,
        diff_stats: Optional[dict] = None,
        extra: Optional[dict] = None,
    ):
        """记录一次运行的汇总信息。"""
        record = {
            "type": "summary",
            "success": success,
            "total_duration_sec": round(total_duration_sec, 1),
            "features_completed": features_completed,
            "features_total": features_total,
            "failed_gates": failed_gates or [],
            "fix_rounds_total": fix_rounds_total,
            "human_interventions": human_interventions,
            "diff_stats": diff_stats or {},
        }
        if extra:
            record.update(extra)
        self._write(record)

    def meta(self, key: str, value):
        """记录元数据(基准测试名称、项目描述等)。"""
        self._write({"type": "meta", "key": key, "value": value})


def load_trajectory(path: str) -> list:
    """从 JSONL 文件加载所有记录。"""
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return records


def show_trajectory(path: str):
    """美观地打印轨迹文件。"""
    records = load_trajectory(path)
    for r in records:
        rtype = r.get("type", "?")
        ts = r.get("_ts", "?")
        if rtype == "meta":
            print(f"[{ts}] META: {r.get('key')} = {r.get('value')}")
        elif rtype == "event":
            icon = "OK" if r.get("status") == "pass" else "!!"
            feat = r.get("feature", "?")
            agent = r.get("agent", "?")
            gate = r.get("gate", "?")
            rnd = r.get("fix_round", 0)
            err = r.get("error_summary", "")
            dur = r.get("duration_sec", 0)
            line = f"[{ts}] {icon} {feat} | {agent}/{gate} | 轮次={rnd} | {dur}s"
            if err:
                line += f" | {err}"
            print(line)
        elif rtype == "summary":
            icon = "PASS" if r.get("success") else "FAIL"
            fc = r.get("features_completed", 0)
            ft = r.get("features_total", 0)
            dur = r.get("total_duration_sec", 0)
            fg = r.get("failed_gates", [])
            fr = r.get("fix_rounds_total", 0)
            hi = r.get("human_interventions", 0)
            print(f"\n[{ts}] SUMMARY: {icon}")
            print(f"  功能: {fc}/{ft}")
            print(f"  耗时: {dur}s")
            print(f"  修复轮次: {fr}")
            print(f"  人工干预: {hi}")
            if fg:
                print(f"  失败质量门禁: {', '.join(fg)}")


def stats_trajectories(directory: str):
    """汇总目录下所有轨迹文件的统计数据。"""
    dir_path = Path(directory)
    if not dir_path.exists():
        print(f"目录不存在: {directory}")
        return

    all_summaries = []
    all_events = []

    for f in sorted(dir_path.glob("*.jsonl")):
        records = load_trajectory(str(f))
        for r in records:
            if r.get("type") == "summary":
                all_summaries.append({**r, "_file": f.name})
            elif r.get("type") == "event":
                all_events.append(r)

    if not all_summaries:
        print("未找到轨迹汇总记录。")
        return

    total_runs = len(all_summaries)
    successes = sum(1 for s in all_summaries if s.get("success"))
    total_features = sum(s.get("features_completed", 0) for s in all_summaries)
    total_duration = sum(s.get("total_duration_sec", 0) for s in all_summaries)
    total_fix_rounds = sum(s.get("fix_rounds_total", 0) for s in all_summaries)
    total_human = sum(s.get("human_interventions", 0) for s in all_summaries)

    # 按质量门禁统计失败率
    gate_failures = {}
    for e in all_events:
        if e.get("status") == "fail":
            gate = e.get("gate", "?")
            gate_failures[gate] = gate_failures.get(gate, 0) + 1

    print(f"轨迹统计(共 {total_runs} 次运行)")
    print("=" * 40)
    print(f"  成功率: {successes}/{total_runs} ({100*successes//max(total_runs,1)}%)")
    print(f"  完成功能总数: {total_features}")
    print(f"  总耗时: {total_duration:.0f}s ({total_duration/60:.1f}min)")
    print(f"  修复轮次总数: {total_fix_rounds}")
    print(f"  人工干预总数: {total_human}")
    if gate_failures:
        print(f"\n  质量门禁失败分布:")
        for gate, count in sorted(gate_failures.items(), key=lambda x: -x[1]):
            print(f"    {gate}: {count} 次失败")

    # 每次运行的明细表
    print(f"\n  单次运行明细:")
    print(f"  {'File':<40} {'Result':<6} {'Features':<10} {'Duration':<10} {'FixRnds':<8} {'Human':<6}")
    print(f"  {'-'*40} {'-'*6} {'-'*10} {'-'*10} {'-'*8} {'-'*6}")
    for s in all_summaries:
        icon = "PASS" if s.get("success") else "FAIL"
        fc = s.get("features_completed", 0)
        ft = s.get("features_total", 0)
        dur = s.get("total_duration_sec", 0)
        fr = s.get("fix_rounds_total", 0)
        hi = s.get("human_interventions", 0)
        print(f"  {s['_file']:<40} {icon:<6} {fc}/{ft:<8} {dur:<10.0f} {fr:<8} {hi:<6}")


def main():
    parser = argparse.ArgumentParser(description="轨迹记录器与查看器")
    sub = parser.add_subparsers(dest="cmd")

    # record: 追加单个事件
    rec_p = sub.add_parser("record", help="记录一条轨迹事件")
    rec_p.add_argument("--run", required=True, help="运行 ID(用作文件名主干)")
    rec_p.add_argument("--feature", required=True, help="功能 ID,例如 F003")
    rec_p.add_argument("--agent", required=True, help="Agent 名称:coder/reviewer/verifier")
    rec_p.add_argument("--gate", required=True, help="质量门禁名称:build/typecheck/test 等")
    rec_p.add_argument("--status", required=True, choices=["pass", "fail"], help="pass 或 fail")
    rec_p.add_argument("--error", default="", help="错误摘要(用于失败场景)")
    rec_p.add_argument("--round", type=int, default=0, help="修复轮次编号")
    rec_p.add_argument("--duration", type=float, default=0, help="耗时(秒)")

    # meta: 记录运行元数据
    meta_p = sub.add_parser("meta", help="记录运行元数据")
    meta_p.add_argument("--run", required=True, help="运行 ID")
    meta_p.add_argument("--key", required=True, help="元数据键")
    meta_p.add_argument("--value", required=True, help="元数据值")

    # summary: 记录运行汇总
    sum_p = sub.add_parser("summary", help="记录运行汇总")
    sum_p.add_argument("--run", required=True, help="运行 ID")
    sum_p.add_argument("--success", required=True, choices=["true", "false"])
    sum_p.add_argument("--features-completed", type=int, default=0)
    sum_p.add_argument("--features-total", type=int, default=0)
    sum_p.add_argument("--duration", type=float, default=0, help="总耗时(秒)")
    sum_p.add_argument("--failed-gates", default="", help="逗号分隔的失败质量门禁")
    sum_p.add_argument("--fix-rounds", type=int, default=0)
    sum_p.add_argument("--human-interventions", type=int, default=0)

    show_p = sub.add_parser("show", help="展示一个轨迹文件")
    show_p.add_argument("file", help=".jsonl 轨迹文件路径")

    stats_p = sub.add_parser("stats", help="汇总所有轨迹的统计信息")
    stats_p.add_argument("directory", help="包含 .jsonl 文件的目录")

    args = parser.parse_args()

    # 根据 --run 推断轨迹文件路径
    run_id = getattr(args, "run", None)
    traj_dir = os.environ.get("HARNESS_TRAJECTORY_DIR", str(Path(".harness/trajectories").resolve()))
    traj_path = os.path.join(traj_dir, f"{run_id}.jsonl") if run_id else None

    if args.cmd == "record":
        traj = Trajectory(traj_path)
        traj.event(
            feature=args.feature, agent=args.agent, gate=args.gate,
            status=args.status, error_summary=args.error,
            fix_round=args.round, duration_sec=args.duration,
        )
    elif args.cmd == "meta":
        traj = Trajectory(traj_path)
        traj.meta(args.key, args.value)
    elif args.cmd == "summary":
        traj = Trajectory(traj_path)
        traj.summary(
            success=args.success == "true",
            total_duration_sec=args.duration,
            features_completed=args.features_completed,
            features_total=args.features_total,
            failed_gates=[g.strip() for g in args.failed_gates.split(",") if g.strip()],
            fix_rounds_total=args.fix_rounds,
            human_interventions=args.human_interventions,
        )
    elif args.cmd == "show":
        show_trajectory(args.file)
    elif args.cmd == "stats":
        stats_trajectories(args.directory)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
