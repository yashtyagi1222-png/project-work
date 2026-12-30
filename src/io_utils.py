"""Export and import helpers for task collections."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from src.task_manager import Task, TaskManager


def export_json(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks to a JSON file and return the exported count."""
    items = [asdict(task) for task in tasks]
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(items, indent=2) + "\n", encoding="utf-8")
    return len(items)


def export_csv(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks to a CSV file and return the exported count."""
    items = list(tasks)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["id", "title", "done", "priority", "due_date", "tags", "created_at"]
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for task in items:
            row = asdict(task)
            row["tags"] = ",".join(task.tags)
            row["due_date"] = task.due_date or ""
            writer.writerow(row)
    return len(items)


def import_json(manager: TaskManager, input_path: Path | str) -> int:
    """Append tasks from a JSON file into the given TaskManager."""
    source = Path(input_path)
    raw = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Import file must contain a JSON array of tasks.")
    count = 0
    for item in raw:
        if not isinstance(item, dict) or "title" not in item:
            raise ValueError("Each imported task must be an object with a 'title' field.")
        task = manager.add(
            title=item["title"],
            priority=item.get("priority", "medium"),
            due_date=item.get("due_date"),
            tags=item.get("tags", []),
        )
        if item.get("done"):
            manager.complete(task.id)
        count += 1
    return count
