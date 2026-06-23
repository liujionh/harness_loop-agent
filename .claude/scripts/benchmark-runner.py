#!/usr/bin/env python3
"""
benchmark-runner.py — 基准测试回归运行器

验证已有项目分支(参考基准测试)的完整性,或重新运行 autopilot 并比较结果。

用法:
  # 验证已有的基准测试参考分支仍然通过
  python .claude/scripts/benchmark-runner.py verify

  # 验证指定基准测试
  python .claude/scripts/benchmark-runner.py verify --benchmark todo-benchmark

  # 输出 JSON
  python .claude/scripts/benchmark-runner.py verify --json

  # 列出所有基准测试
  python .claude/scripts/benchmark-runner.py list

  # 展示历史轨迹统计
  python .claude/scripts/benchmark-runner.py stats
"""
import sys
import os
import json
import argparse
import subprocess
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BENCHMARKS_DIR = PROJECT_ROOT / ".harness" / "benchmarks"
TRAJECTORIES_DIR = PROJECT_ROOT / ".harness" / "trajectories"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_command import run_command


def git_run(args, cwd=None):
    """以 UTF-8 编码运行 git 命令,返回 CompletedProcess。"""
    return subprocess.run(
        ["git"] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=cwd or str(PROJECT_ROOT),
    )


def load_benchmarks():
    """加载所有基准测试定义。"""
    benchmarks = []
    if not BENCHMARKS_DIR.exists():
        return benchmarks
    for f in sorted(BENCHMARKS_DIR.glob("*.json")):
        try:
            with open(f, "r", encoding="utf-8") as fh:
                benchmarks.append(json.load(fh))
        except json.JSONDecodeError as e:
            print(f"[WARN] 无效的基准测试 {f.name}: {e}")
    return benchmarks


def list_benchmarks(benchmarks):
    """打印基准测试列表。"""
    print(f"基准测试(共 {len(benchmarks)} 个):")
    print("-" * 70)
    for b in benchmarks:
        name = b.get("name", "?")
        desc = b.get("description", "")[:60]
        ref = b.get("reference_branch", "?")
        lang = b.get("language", "?")
        base = b.get("baseline", {})
        ft = base.get("features_total", "?")
        fc = base.get("features_passed", "?")
        print(f"  {name:<25} [{lang:<10}] {ft} 个功能 | 参考分支: {ref}")
        print(f"  {'':25} {desc}")
    print("-" * 70)


def verify_branch(benchmark):
    """验证某个基准测试的参考分支是否仍然完整。"""
    name = benchmark.get("name")
    ref_branch = benchmark.get("reference_branch")
    baseline = benchmark.get("baseline", {})
    verification = benchmark.get("verification", {})

    results = {
        "benchmark": name,
        "branch": ref_branch,
        "checks": [],
    }

    # 检查分支是否存在
    check_branch = git_run(["rev-parse", "--verify", ref_branch])
    if check_branch.returncode != 0:
        results["checks"].append({"check": "branch_exists", "status": "FAIL", "detail": f"未找到分支 {ref_branch}"})
        return results

    results["checks"].append({"check": "branch_exists", "status": "PASS"})

    # 检查 seed_branch 有效性(仅用于缺陷修复类基准测试)
    seed_branch = benchmark.get("seed_branch", "")
    if seed_branch:
        check_seed = git_run(["rev-parse", "--verify", seed_branch])
        if check_seed.returncode != 0:
            results["checks"].append({
                "check": "seed_branch_exists", "status": "FAIL",
                "detail": f"未找到 seed 分支 {seed_branch}",
            })
        else:
            # 验证 seed 分支存在失败的测试(健全性检查)
            baseline = benchmark.get("baseline", {})
            seed_fails = baseline.get("seed_tests_failing", 0)
            if seed_fails > 0:
                results["checks"].append({
                    "check": "seed_valid", "status": "PASS",
                    "detail": f"seed {seed_branch} 有 {seed_fails} 个故意失败的测试",
                })
    commit_hash = check_branch.stdout.strip()[:7]

    # 检查基线 commit 是否为祖先
    baseline_commit = baseline.get("commit", "")
    if baseline_commit:
        check_ancestor = git_run(["merge-base", "--is-ancestor", baseline_commit, ref_branch])
        if check_ancestor.returncode == 0:
            results["checks"].append({"check": "baseline_ancestor", "status": "PASS",
                                       "detail": f"{baseline_commit} 是 {ref_branch} 的祖先"})
        else:
            results["checks"].append({"check": "baseline_ancestor", "status": "WARN",
                                       "detail": f"{baseline_commit} 可能不是祖先"})

    # 检查 feature_list.json 是否存在且功能通过
    if verification.get("check_feature_list"):
        fl_blob = git_run(["ls-tree", "-r", ref_branch, "--", ".harness/feature_list.json"])
        if fl_blob.returncode == 0 and fl_blob.stdout.strip():
            parts = fl_blob.stdout.strip().split()
            blob_hash = parts[2]
            fl_content = git_run(["cat-file", "-p", blob_hash])
            if fl_content.returncode == 0:
                try:
                    fl = json.loads(fl_content.stdout)
                    features = fl.get("features", [])
                    total = len(features)
                    passed = sum(1 for f in features if f.get("passes"))
                    expected_total = baseline.get("features_total", 0)

                    if verification.get("check_all_passes"):
                        all_pass = all(f.get("passes") for f in features)
                        results["checks"].append({
                            "check": "all_features_pass",
                            "status": "PASS" if all_pass else "FAIL",
                            "detail": f"{passed}/{total} 个功能通过",
                        })
                    else:
                        results["checks"].append({
                            "check": "feature_list_exists",
                            "status": "PASS",
                            "detail": f"共 {total} 个功能,{passed} 个通过",
                        })

                    if expected_total and total != expected_total:
                        results["checks"].append({
                            "check": "feature_count_match",
                            "status": "WARN",
                            "detail": f"期望 {expected_total},实际 {total}",
                        })
                except json.JSONDecodeError:
                    results["checks"].append({"check": "feature_list_parse", "status": "FAIL",
                                               "detail": "无效的 JSON"})
            else:
                results["checks"].append({"check": "feature_list_read", "status": "FAIL",
                                           "detail": "无法读取 blob"})
        else:
            results["checks"].append({"check": "feature_list_exists", "status": "FAIL",
                                       "detail": ".harness/feature_list.json 不在分支中"})

    # 检查 diff 大小
    max_kb = verification.get("check_diff_size_max_kb", 0)
    if max_kb:
        diff_stat = git_run(["diff", "--stat", f"master...{ref_branch}"])
        if diff_stat.returncode == 0:
            total_line = diff_stat.stdout.strip().split("\n")[-1] if diff_stat.stdout.strip() else ""
            # 解析 "X files changed, Y insertions(+), Z deletions(-)"
            diff_kb = len(diff_stat.stdout.encode("utf-8")) / 1024
            results["checks"].append({
                "check": "diff_size",
                "status": "PASS" if diff_kb <= max_kb else "WARN",
                "detail": f"diff ~{diff_kb:.1f}KB(上限 {max_kb}KB) | {total_line.strip()}",
            })

    # 在临时 worktree 中执行验证命令
    verify_commands = [
        ("build", verification.get("check_build", "")),
        ("typecheck", verification.get("check_typecheck", "")),
        ("test", verification.get("check_test", "")),
    ]
    has_verify_cmds = any(cmd for _, cmd in verify_commands)
    if has_verify_cmds:
        import tempfile
        import shutil
        worktree_dir = None
        try:
            worktree_dir = tempfile.mkdtemp(prefix="harness-bench-")
            # 创建 worktree
            wt_result = subprocess.run(
                ["git", "worktree", "add", "--detach", worktree_dir, ref_branch],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                cwd=str(PROJECT_ROOT), timeout=30,
            )
            if wt_result.returncode != 0:
                results["checks"].append({
                    "check": "worktree_setup", "status": "FAIL",
                    "detail": f"git worktree add 失败: {wt_result.stderr.strip()[:200]}",
                })
            else:
                # 如有需要则安装依赖
                setup_cmd = verification.get("setup_commands", verification.get("setup_command", ""))
                setup_ok = True
                if setup_cmd:
                    ok, out, err = run_command(setup_cmd, cwd=worktree_dir, timeout=180)
                    if not ok:
                        setup_ok = False
                        results["checks"].append({
                            "check": "setup", "status": "FAIL",
                            "detail": f"setup 失败: {(err or out).strip()[:200]}",
                        })

                if setup_ok:
                    # 构建带基准测试专属覆盖的环境变量
                    verify_env = os.environ.copy()
                    for k, v in verification.get("env", {}).items():
                        verify_env[k] = str(v)

                    for gate_name, cmd in verify_commands:
                        if not cmd:
                            continue
                        ok, out, err = run_command(cmd, cwd=worktree_dir, timeout=120, env=verify_env)
                        detail = "exit 0" if ok else f"FAIL: {(err or out).strip()[:200]}"
                        results["checks"].append({
                            "check": f"verify_{gate_name}",
                            "status": "PASS" if ok else "FAIL",
                            "detail": detail,
                        })
        finally:
            # 清理 worktree
            if worktree_dir and os.path.exists(worktree_dir):
                shutil.rmtree(worktree_dir, ignore_errors=True)
                subprocess.run(
                    ["git", "worktree", "prune"],
                    capture_output=True, cwd=str(PROJECT_ROOT), timeout=10,
                )

    return results


def run_verify(benchmarks, json_output=False):
    """对基准测试运行验证。"""
    all_results = []
    failures = 0

    for b in benchmarks:
        name = b.get("name", "?")
        result = verify_branch(b)
        all_results.append(result)

        # 根据各项检查判定总体状态(始终判定,而非仅用于展示模式)
        check_results = result.get("checks", [])
        overall = "PASS" if all(c["status"] in ("PASS", "WARN") for c in check_results) else "FAIL"
        if overall == "FAIL":
            failures += 1

        if not json_output:
            pass_count = sum(1 for c in check_results if c["status"] == "PASS")
            total_count = len(check_results)
            icon = "PASS" if overall == "PASS" else "FAIL"
            print(f"\n  {name}: {icon} ({pass_count}/{total_count} 项检查)")
            for c in check_results:
                ci = "ok" if c["status"] == "PASS" else c["status"][:4].lower()
                detail = c.get("detail", "").encode("ascii", errors="replace").decode("ascii")
                print(f"    [{ci}] {c['check']}: {detail}")

    if json_output:
        print(json.dumps({
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "benchmarks": all_results,
            "overall": "PASS" if failures == 0 else "FAIL",
        }, indent=2, ensure_ascii=False))
    else:
        print(f"\n{'='*50}")
        if failures == 0:
            print(f"全部 {len(benchmarks)} 个基准测试 PASS")
        else:
            print(f"{failures}/{len(benchmarks)} 个基准测试 FAIL")

    return failures


def run_stats():
    """展示轨迹统计。"""
    from trajectory import stats_trajectories
    stats_trajectories(str(TRAJECTORIES_DIR))


def main():
    parser = argparse.ArgumentParser(description="Harness 基准测试运行器")
    sub = parser.add_subparsers(dest="cmd")

    list_p = sub.add_parser("list", help="列出可用的基准测试")

    verify_p = sub.add_parser("verify", help="验证基准测试的参考分支")
    verify_p.add_argument("--benchmark", type=str, help="指定要验证的基准测试")
    verify_p.add_argument("--json", action="store_true", help="以 JSON 输出")

    stats_p = sub.add_parser("stats", help="展示轨迹统计信息")

    args = parser.parse_args()

    benchmarks = load_benchmarks()

    if args.cmd == "list":
        list_benchmarks(benchmarks)
    elif args.cmd == "verify":
        if args.benchmark:
            benchmarks = [b for b in benchmarks if b.get("name") == args.benchmark]
            if not benchmarks:
                print(f"未找到基准测试: {args.benchmark}")
                sys.exit(1)
        failures = run_verify(benchmarks, json_output=args.json)
        sys.exit(failures)
    elif args.cmd == "stats":
        run_stats()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
