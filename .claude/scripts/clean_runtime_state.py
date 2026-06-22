#!/usr/bin/env python3
"""Clean stale Harness runtime markers without changing framework version."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def default_project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def clean_runtime_state(project_root: Path):
    harness_dir = project_root / ".harness"
    harness_dir.mkdir(exist_ok=True)

    changes_dir = harness_dir / "changes"
    changes_dir.mkdir(exist_ok=True)
    gitkeep = changes_dir / ".gitkeep"
    if not gitkeep.exists():
        gitkeep.write_text("", encoding="utf-8")

    session_changes = harness_dir / ".session-changes.txt"
    session_changes.write_text("", encoding="utf-8")

    marker = harness_dir / ".dirty-marker.json"
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    marker.write_text(
        json.dumps({"ts": timestamp, "status": "clean"}, ensure_ascii=False),
        encoding="utf-8",
    )

    return [session_changes, marker, changes_dir]


def main():
    parser = argparse.ArgumentParser(description="Clean Harness runtime state")
    parser.add_argument("--project-root", default=str(default_project_root()))
    args = parser.parse_args()

    changed = clean_runtime_state(Path(args.project_root).resolve())
    for path in changed:
        print(path)


if __name__ == "__main__":
    main()
