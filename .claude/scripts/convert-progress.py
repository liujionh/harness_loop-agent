#!/usr/bin/env python3
"""
Progress tracking conversion and management utility.

Converts legacy progress.txt to structured progress.jsonl format.
Provides append-only logging with machine-readable structured data.
Generates human-readable summaries from JSONL data.

JSONL Schema:
{
  "timestamp": "ISO8601 UTC timestamp",
  "stage": "analysis|planning|coding|review|verification|delivery",
  "feature": "feature ID (e.g., F001)",
  "action": "action description",
  "status": "started|completed|failed|blocked|skipped",
  "agent": "agent name",
  "files_changed": ["file1.ts", "file2.ts"],
  "test_coverage": 85.5,
  "duration_ms": 1234,
  "error": "error message if failed",
  "metadata": {}
}
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


# Regex pattern for legacy progress.txt entries
# Format: [LOOP-RUN 2026-06-24T08:55:16Z] pattern=daily-triage outcome=no-op acted=0 escalated=0
LOOP_RUN_PATTERN = re.compile(
    r'\[LOOP-RUN (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\] '
    r'pattern=(\S+) outcome=(\S+) acted=(\d+) escalated=(\d+)'
)
LOOP_ESCALATED_PATTERN = re.compile(
    r'\[LOOP-ESCALATED (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\] (.+)'
)


def parse_legacy_progress_line(line: str) -> Optional[Dict[str, Any]]:
    """Parse a legacy progress.txt line into structured JSON."""
    line = line.strip()
    if not line or line.startswith('#'):
        return None

    # Parse LOOP-RUN entries
    match = LOOP_RUN_PATTERN.match(line)
    if match:
        timestamp, pattern, outcome, acted, escalated = match.groups()
        return {
            "timestamp": timestamp,
            "stage": "loop",
            "feature": pattern,
            "action": f"Loop execution: {outcome}",
            "status": "completed" if outcome == "no-op" else "escalated" if outcome == "escalated" else "completed",
            "agent": "loop-engine",
            "files_changed": [],
            "metadata": {
                "pattern": pattern,
                "outcome": outcome,
                "acted": int(acted),
                "escalated": int(escalated)
            }
        }

    # Parse LOOP-ESCALATED entries
    match = LOOP_ESCALATED_PATTERN.match(line)
    if match:
        timestamp, message = match.groups()
        return {
            "timestamp": timestamp,
            "stage": "loop",
            "feature": "loop",
            "action": "Loop escalation",
            "status": "escalated",
            "agent": "loop-engine",
            "files_changed": [],
            "metadata": {
                "message": message
            }
        }

    # Generic session format
    # Format: === Session {date} #{sequence} ({Agent}) ===
    session_match = re.match(r'=== Session (\S+) #(\d+) \((.+)\) ===', line)
    if session_match:
        date_str, seq, agent = session_match.groups()
        return {
            "timestamp": date_str,
            "stage": "session",
            "feature": "session",
            "action": f"Session started by {agent}",
            "status": "started",
            "agent": agent,
            "files_changed": [],
            "metadata": {
                "sequence": int(seq)
            }
        }

    # Unparsed line - treat as generic log
    return {
        "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stage": "unknown",
        "feature": "unknown",
        "action": line[:100],  # Truncate long lines
        "status": "logged",
        "agent": "system",
        "files_changed": [],
        "metadata": {"raw": line}
    }


def convert_progress_txt_to_jsonl(
    progress_txt: Path,
    progress_jsonl: Path,
    backup: bool = True
) -> int:
    """Convert legacy progress.txt to progress.jsonl format.

    Returns number of records converted.
    """
    if not progress_txt.exists():
        print(f"No progress.txt found at {progress_txt}")
        return 0

    records: List[Dict[str, Any]] = []

    with open(progress_txt, 'r', encoding='utf-8') as f:
        for line in f:
            parsed = parse_legacy_progress_line(line)
            if parsed:
                records.append(parsed)

    if records:
        # Backup existing JSONL if present
        if progress_jsonl.exists() and backup:
            backup_path = progress_jsonl.with_suffix('.jsonl.bak')
            progress_jsonl.rename(backup_path)
            print(f"Backed up existing {progress_jsonl} to {backup_path}")

        # Write JSONL
        with open(progress_jsonl, 'w', encoding='utf-8') as f:
            for record in records:
                f.write(json.dumps(record) + '\n')

        print(f"Converted {len(records)} records from {progress_txt} to {progress_jsonl}")
        return len(records)

    print(f"No valid records found in {progress_txt}")
    return 0


def append_progress_record(
    progress_jsonl: Path,
    stage: str,
    feature: str,
    action: str,
    status: str,
    agent: str,
    files_changed: Optional[List[str]] = None,
    test_coverage: Optional[float] = None,
    duration_ms: Optional[int] = None,
    error: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Append a new progress record to progress.jsonl."""
    record = {
        "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stage": stage,
        "feature": feature,
        "action": action,
        "status": status,
        "agent": agent,
        "files_changed": files_changed or [],
        "metadata": metadata or {}
    }

    if test_coverage is not None:
        record["test_coverage"] = test_coverage
    if duration_ms is not None:
        record["duration_ms"] = duration_ms
    if error is not None:
        record["error"] = error

    with open(progress_jsonl, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record) + '\n')


def generate_summary(progress_jsonl: Path, summary_md: Path) -> None:
    """Generate human-readable summary from progress.jsonl."""
    if not progress_jsonl.exists():
        print(f"No progress.jsonl found at {progress_jsonl}")
        return

    records: List[Dict[str, Any]] = []
    with open(progress_jsonl, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))

    if not records:
        print(f"No records found in {progress_jsonl}")
        return

    # Group by stage and feature
    by_stage: Dict[str, List[Dict[str, Any]]] = {}
    by_feature: Dict[str, List[Dict[str, Any]]] = {}

    for record in records:
        stage = record.get('stage', 'unknown')
        feature = record.get('feature', 'unknown')

        if stage not in by_stage:
            by_stage[stage] = []
        if feature not in by_feature:
            by_feature[feature] = []

        by_stage[stage].append(record)
        by_feature[feature].append(record)

    # Generate summary
    lines = [
        "# Progress Summary",
        f"Generated: {datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"Total records: {len(records)}",
        "",
        "## By Stage"
    ]

    for stage in sorted(by_stage.keys()):
        stage_records = by_stage[stage]
        completed = sum(1 for r in stage_records if r.get('status') == 'completed')
        failed = sum(1 for r in stage_records if r.get('status') == 'failed')

        lines.append(f"\n### {stage.title()}")
        lines.append(f"- Total: {len(stage_records)} records")
        lines.append(f"- Completed: {completed}")
        lines.append(f"- Failed: {failed}")

        # Show recent activity
        if stage_records:
            latest = max(stage_records, key=lambda x: x.get('timestamp', ''))
            lines.append(f"- Latest: {latest.get('timestamp')} - {latest.get('action', 'N/A')}")

    lines.extend([
        "",
        "## By Feature"
    ])

    for feature in sorted(by_feature.keys()):
        feature_records = by_feature[feature]
        lines.append(f"\n### {feature}")

        for record in feature_records[-5:]:  # Last 5 records
            timestamp = record.get('timestamp', 'N/A')
            action = record.get('action', 'N/A')
            status = record.get('status', 'unknown')
            lines.append(f"- [{timestamp}] {status.upper()}: {action}")

    lines.extend([
        "",
        "## Recent Activity (last 20)"
    ])

    for record in records[-20:]:
        timestamp = record.get('timestamp', 'N/A')
        stage = record.get('stage', 'unknown')
        feature = record.get('feature', 'unknown')
        action = record.get('action', 'N/A')
        status = record.get('status', 'unknown')
        agent = record.get('agent', 'system')

        lines.append(f"- [{timestamp}] [{stage}/{feature}] {status.upper()}: {action} ({agent})")

    # Write summary
    summary_md.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    print(f"Generated summary: {summary_md}")


def main():
    parser = argparse.ArgumentParser(
        description="Progress tracking conversion and management utility"
    )
    parser.add_argument(
        '--convert',
        action='store_true',
        help='Convert legacy progress.txt to progress.jsonl'
    )
    parser.add_argument(
        '--append',
        nargs='+',
        metavar='KEY=VALUE',
        help='Append a new record (e.g., --append stage=coding feature=F001 action="Started implementation")'
    )
    parser.add_argument(
        '--summary',
        action='store_true',
        help='Generate progress-summary.md from progress.jsonl'
    )
    parser.add_argument(
        '--harness-dir',
        type=Path,
        default=Path('.harness'),
        help='Path to harness directory (default: .harness)'
    )
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Do not backup existing progress.jsonl when converting'
    )

    args = parser.parse_args()

    progress_txt = args.harness_dir / 'progress.txt'
    progress_jsonl = args.harness_dir / 'progress.jsonl'
    summary_md = args.harness_dir / 'progress-summary.md'

    if args.convert:
        count = convert_progress_txt_to_jsonl(
            progress_txt,
            progress_jsonl,
            backup=not args.no_backup
        )
        if count > 0:
            generate_summary(progress_jsonl, summary_md)

    elif args.append:
        # Parse KEY=VALUE pairs
        data = {}
        for item in args.append:
            if '=' in item:
                key, value = item.split('=', 1)
                data[key] = value
            else:
                print(f"Invalid key-value pair: {item}", file=sys.stderr)
                sys.exit(1)

        append_progress_record(
            progress_jsonl,
            stage=data.get('stage', 'unknown'),
            feature=data.get('feature', 'unknown'),
            action=data.get('action', ''),
            status=data.get('status', 'logged'),
            agent=data.get('agent', 'system'),
            files_changed=data.get('files_changed', '').split(',') if data.get('files_changed') else None,
            test_coverage=float(data['test_coverage']) if data.get('test_coverage') else None,
            duration_ms=int(data['duration_ms']) if data.get('duration_ms') else None,
            error=data.get('error'),
            metadata=json.loads(data['metadata']) if data.get('metadata') else None
        )
        print(f"Appended record to {progress_jsonl}")

    elif args.summary:
        generate_summary(progress_jsonl, summary_md)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
