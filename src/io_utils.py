"""Export and import helpers for task collections."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterable

from src.task_manager import Task, TaskManager

CSV_FIELDS = [
    "id",
    "title",
    "done",
    "priority",
    "due_date",
    "tags",
    "notes",
    "archived",
    "created_at",
]


def _parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1", "yes")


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
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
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
            notes=item.get("notes", ""),
        )
        if item.get("done"):
            manager.complete(task.id)
        if item.get("archived"):
            manager.archive(task.id)
        count += 1
    return count


def import_csv(manager: TaskManager, input_path: Path | str) -> int:
    """Append tasks from a CSV file into the given TaskManager."""
    source = Path(input_path)
    count = 0
    with source.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "title" not in reader.fieldnames:
            raise ValueError("CSV import file must contain a 'title' column.")
        for row in reader:
            raw_tags = row.get("tags") or ""
            tags = [part.strip() for part in raw_tags.split(",") if part.strip()]
            task = manager.add(
                title=row["title"],
                priority=(row.get("priority") or "medium").strip().lower(),
                due_date=row.get("due_date") or None,
                tags=tags,
                notes=row.get("notes") or "",
            )
            if _parse_bool(row.get("done", "")):
                manager.complete(task.id)
            if _parse_bool(row.get("archived", "")):
                manager.archive(task.id)
            count += 1
    return count
