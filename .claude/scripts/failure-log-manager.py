#!/usr/bin/env python3
"""
failure-log-manager.py — Failure-log archiving, aggregation, and sliding window management

Commands:
  tail   — Read last N records (default 5)
  archive — Archive old records to .harness/sessions/failure-log-archive-{date}.jsonl
  summary — Aggregate failure patterns by feature+gate
  clean   — Clean main file after archiving

Usage:
  python .claude/scripts/failure-log-manager.py tail [--n 5]
  python .claude/scripts/failure-log-manager.py archive [--max-keep 20]
  python .claude/scripts/failure-log-manager.py summary
  python .claude/scripts/failure-log-manager.py clean [--max-keep 20]
"""
import sys
import os
import json
import argparse
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FAILURE_LOG = PROJECT_ROOT / ".harness" / "failure-log.jsonl"
ARCHIVE_DIR = PROJECT_ROOT / ".harness" / "sessions"


def load_records(path=None):
    path = path or FAILURE_LOG
    if not path.exists():
        return []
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


def write_records(records, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def append_records(records, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def cmd_tail(n=5):
    records = load_records()
    tail = records[-n:] if records else []
    for r in tail:
        print(json.dumps(r, ensure_ascii=False))
    if not tail:
        print(f"[failure-log] empty (no records or file does not exist)")
    return tail


def cmd_archive(max_keep=20):
    records = load_records()
    if len(records) <= max_keep:
        print(f"[failure-log] {len(records)} records, within limit ({max_keep}), nothing to archive")
        return 0

    to_archive = records[:-max_keep]
    to_keep = records[-max_keep:]

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    archive_path = ARCHIVE_DIR / f"failure-log-archive-{date_str}.jsonl"

    append_records(to_archive, archive_path)
    write_records(to_keep, FAILURE_LOG)

    print(f"[failure-log] archived {len(to_archive)} records to {archive_path}")
    print(f"[failure-log] kept {len(to_keep)} recent records")
    return len(to_archive)


def cmd_summary():
    records = load_records()
    if not records:
        print("[failure-log] no records to summarize")
        return

    # Aggregate by feature+gate
    patterns = defaultdict(lambda: {"count": 0, "details": [], "suggestions": set()})
    for r in records:
        key = f"{r.get('feature', '?')}|{r.get('gate', '?')}|{r.get('stage', '?')}"
        entry = patterns[key]
        entry["count"] += 1
        detail = r.get("detail", "")
        if detail and len(entry["details"]) < 3:
            entry["details"].append(detail)
        suggestion = r.get("suggestion", "")
        if suggestion:
            entry["suggestions"].add(suggestion)

    print(f"Failure Pattern Summary ({len(records)} records, {len(patterns)} unique patterns)")
    print("=" * 60)
    for key, info in sorted(patterns.items(), key=lambda x: -x[1]["count"]):
        parts = key.split("|")
        feature, gate, stage = parts[0], parts[1], parts[2]
        print(f"\n  {feature} / {gate} / {stage} — {info['count']}x")
        for d in info["details"]:
            print(f"    detail: {d}")
        for s in info["suggestions"]:
            print(f"    fix: {s}")


def cmd_clean(max_keep=20):
    archived = cmd_archive(max_keep)
    if archived > 0:
        print(f"[failure-log] cleaned, {archived} records archived")
    return archived


def main():
    parser = argparse.ArgumentParser(description="Failure-Log Manager")
    sub = parser.add_subparsers(dest="cmd")

    tail_p = sub.add_parser("tail", help="Show last N records")
    tail_p.add_argument("--n", type=int, default=5, help="Number of records (default 5)")

    archive_p = sub.add_parser("archive", help="Archive old records")
    archive_p.add_argument("--max-keep", type=int, default=20, help="Keep last N records (default 20)")

    sub.add_parser("summary", help="Aggregate failure patterns")

    clean_p = sub.add_parser("clean", help="Archive and clean")
    clean_p.add_argument("--max-keep", type=int, default=20, help="Keep last N records (default 20)")

    args = parser.parse_args()

    if args.cmd == "tail":
        cmd_tail(args.n)
    elif args.cmd == "archive":
        cmd_archive(args.max_keep)
    elif args.cmd == "summary":
        cmd_summary()
    elif args.cmd == "clean":
        cmd_clean(args.max_keep)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
