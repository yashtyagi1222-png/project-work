"""Append-only JSONL audit log for task lifecycle events."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

DEFAULT_HISTORY_PATH = Path("task_history.jsonl")


def record_event(
    path: Path | str,
    event: str,
    task_id: Optional[int] = None,
    detail: str = "",
) -> dict:
    """Append a structured event record to the JSONL audit log."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "task_id": task_id,
        "detail": detail,
    }
    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return entry


def read_history(
    path: Path | str = DEFAULT_HISTORY_PATH,
    limit: Optional[int] = None,
) -> List[dict]:
    """Read audit log entries newest-first."""
    log_path = Path(path)
    if not log_path.exists():
        return []
    entries: List[dict] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if text:
            entries.append(json.loads(text))
    entries.reverse()
    if limit is not None and limit >= 0:
        return entries[:limit]
    return entries
