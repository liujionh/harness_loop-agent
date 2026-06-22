#!/usr/bin/env python3
"""
benchmark-runner.py — Benchmark Regression Runner

Verify integrity of existing project branches (reference benchmarks), or re-run autopilot and compare results.

Usage:
  # Verify existing benchmark reference branches still pass
  python .claude/scripts/benchmark-runner.py verify

  # Verify specific benchmark
  python .claude/scripts/benchmark-runner.py verify --benchmark todo-benchmark

  # Output JSON
  python .claude/scripts/benchmark-runner.py verify --json

  # List all benchmarks
  python .claude/scripts/benchmark-runner.py list

  # Show historical trajectory stats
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
    """Run git command with UTF-8 encoding, return CompletedProcess."""
    return subprocess.run(
        ["git"] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=cwd or str(PROJECT_ROOT),
    )


def load_benchmarks():
    """Load all benchmark definitions."""
    benchmarks = []
    if not BENCHMARKS_DIR.exists():
        return benchmarks
    for f in sorted(BENCHMARKS_DIR.glob("*.json")):
        try:
            with open(f, "r", encoding="utf-8") as fh:
                benchmarks.append(json.load(fh))
        except json.JSONDecodeError as e:
            print(f"[WARN] Invalid benchmark {f.name}: {e}")
    return benchmarks


def list_benchmarks(benchmarks):
    """Print benchmark list."""
    print(f"Benchmarks ({len(benchmarks)}):")
    print("-" * 70)
    for b in benchmarks:
        name = b.get("name", "?")
        desc = b.get("description", "")[:60]
        ref = b.get("reference_branch", "?")
        lang = b.get("language", "?")
        base = b.get("baseline", {})
        ft = base.get("features_total", "?")
        fc = base.get("features_passed", "?")
        print(f"  {name:<25} [{lang:<10}] {ft} features | ref: {ref}")
        print(f"  {'':25} {desc}")
    print("-" * 70)


def verify_branch(benchmark):
    """Verify a benchmark's reference branch is still intact."""
    name = benchmark.get("name")
    ref_branch = benchmark.get("reference_branch")
    baseline = benchmark.get("baseline", {})
    verification = benchmark.get("verification", {})

    results = {
        "benchmark": name,
        "branch": ref_branch,
        "checks": [],
    }

    # Check branch exists
    check_branch = git_run(["rev-parse", "--verify", ref_branch])
    if check_branch.returncode != 0:
        results["checks"].append({"check": "branch_exists", "status": "FAIL", "detail": f"branch {ref_branch} not found"})
        return results

    results["checks"].append({"check": "branch_exists", "status": "PASS"})

    # Check seed_branch validity (bugfix benchmarks only)
    seed_branch = benchmark.get("seed_branch", "")
    if seed_branch:
        check_seed = git_run(["rev-parse", "--verify", seed_branch])
        if check_seed.returncode != 0:
            results["checks"].append({
                "check": "seed_branch_exists", "status": "FAIL",
                "detail": f"seed branch {seed_branch} not found",
            })
        else:
            # Verify seed branch has failing tests (sanity check)
            baseline = benchmark.get("baseline", {})
            seed_fails = baseline.get("seed_tests_failing", 0)
            if seed_fails > 0:
                results["checks"].append({
                    "check": "seed_valid", "status": "PASS",
                    "detail": f"seed {seed_branch} has {seed_fails} intentionally failing tests",
                })
    commit_hash = check_branch.stdout.strip()[:7]

    # Check baseline commit is ancestor
    baseline_commit = baseline.get("commit", "")
    if baseline_commit:
        check_ancestor = git_run(["merge-base", "--is-ancestor", baseline_commit, ref_branch])
        if check_ancestor.returncode == 0:
            results["checks"].append({"check": "baseline_ancestor", "status": "PASS",
                                       "detail": f"{baseline_commit} is ancestor of {ref_branch}"})
        else:
            results["checks"].append({"check": "baseline_ancestor", "status": "WARN",
                                       "detail": f"{baseline_commit} may not be ancestor"})

    # Check feature_list.json exists and features pass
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
                            "detail": f"{passed}/{total} features passed",
                        })
                    else:
                        results["checks"].append({
                            "check": "feature_list_exists",
                            "status": "PASS",
                            "detail": f"{total} features, {passed} passed",
                        })

                    if expected_total and total != expected_total:
                        results["checks"].append({
                            "check": "feature_count_match",
                            "status": "WARN",
                            "detail": f"expected {expected_total}, got {total}",
                        })
                except json.JSONDecodeError:
                    results["checks"].append({"check": "feature_list_parse", "status": "FAIL",
                                               "detail": "invalid JSON"})
            else:
                results["checks"].append({"check": "feature_list_read", "status": "FAIL",
                                           "detail": "cannot read blob"})
        else:
            results["checks"].append({"check": "feature_list_exists", "status": "FAIL",
                                       "detail": ".harness/feature_list.json not in branch"})

    # Check diff size
    max_kb = verification.get("check_diff_size_max_kb", 0)
    if max_kb:
        diff_stat = git_run(["diff", "--stat", f"master...{ref_branch}"])
        if diff_stat.returncode == 0:
            total_line = diff_stat.stdout.strip().split("\n")[-1] if diff_stat.stdout.strip() else ""
            # Parse "X files changed, Y insertions(+), Z deletions(-)"
            diff_kb = len(diff_stat.stdout.encode("utf-8")) / 1024
            results["checks"].append({
                "check": "diff_size",
                "status": "PASS" if diff_kb <= max_kb else "WARN",
                "detail": f"diff ~{diff_kb:.1f}KB (max {max_kb}KB) | {total_line.strip()}",
            })

    # Execute verification commands in a temporary worktree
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
            # Create worktree
            wt_result = subprocess.run(
                ["git", "worktree", "add", "--detach", worktree_dir, ref_branch],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                cwd=str(PROJECT_ROOT), timeout=30,
            )
            if wt_result.returncode != 0:
                results["checks"].append({
                    "check": "worktree_setup", "status": "FAIL",
                    "detail": f"git worktree add failed: {wt_result.stderr.strip()[:200]}",
                })
            else:
                # Install dependencies if needed
                setup_cmd = verification.get("setup_commands", verification.get("setup_command", ""))
                setup_ok = True
                if setup_cmd:
                    ok, out, err = run_command(setup_cmd, cwd=worktree_dir, timeout=180)
                    if not ok:
                        setup_ok = False
                        results["checks"].append({
                            "check": "setup", "status": "FAIL",
                            "detail": f"setup failed: {(err or out).strip()[:200]}",
                        })

                if setup_ok:
                    # Build env with benchmark-specific overrides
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
            # Clean up worktree
            if worktree_dir and os.path.exists(worktree_dir):
                shutil.rmtree(worktree_dir, ignore_errors=True)
                subprocess.run(
                    ["git", "worktree", "prune"],
                    capture_output=True, cwd=str(PROJECT_ROOT), timeout=10,
                )

    return results


def run_verify(benchmarks, json_output=False):
    """Run verification for benchmarks."""
    all_results = []
    failures = 0

    for b in benchmarks:
        name = b.get("name", "?")
        result = verify_branch(b)
        all_results.append(result)

        # Determine overall status from checks (always, not just in display mode)
        check_results = result.get("checks", [])
        overall = "PASS" if all(c["status"] in ("PASS", "WARN") for c in check_results) else "FAIL"
        if overall == "FAIL":
            failures += 1

        if not json_output:
            pass_count = sum(1 for c in check_results if c["status"] == "PASS")
            total_count = len(check_results)
            icon = "PASS" if overall == "PASS" else "FAIL"
            print(f"\n  {name}: {icon} ({pass_count}/{total_count} checks)")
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
            print(f"All {len(benchmarks)} benchmarks PASS")
        else:
            print(f"{failures}/{len(benchmarks)} benchmarks FAIL")

    return failures


def run_stats():
    """Show trajectory stats."""
    from trajectory import stats_trajectories
    stats_trajectories(str(TRAJECTORIES_DIR))


def main():
    parser = argparse.ArgumentParser(description="Harness Benchmark Runner")
    sub = parser.add_subparsers(dest="cmd")

    list_p = sub.add_parser("list", help="List available benchmarks")

    verify_p = sub.add_parser("verify", help="Verify benchmark reference branches")
    verify_p.add_argument("--benchmark", type=str, help="Specific benchmark to verify")
    verify_p.add_argument("--json", action="store_true", help="Output as JSON")

    stats_p = sub.add_parser("stats", help="Show trajectory statistics")

    args = parser.parse_args()

    benchmarks = load_benchmarks()

    if args.cmd == "list":
        list_benchmarks(benchmarks)
    elif args.cmd == "verify":
        if args.benchmark:
            benchmarks = [b for b in benchmarks if b.get("name") == args.benchmark]
            if not benchmarks:
                print(f"Benchmark not found: {args.benchmark}")
                sys.exit(1)
        failures = run_verify(benchmarks, json_output=args.json)
        sys.exit(failures)
    elif args.cmd == "stats":
        run_stats()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
