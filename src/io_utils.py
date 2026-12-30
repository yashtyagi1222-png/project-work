"""Export and import helpers for task collections."""

from __future__ import annotations

import csv
import html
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
    "recurrence",
    "subtasks",
    "estimate_minutes",
    "logged_minutes",
    "blocked_by",
    "project",
    "created_at",
    "completed_at",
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
            row["recurrence"] = task.recurrence or ""
            row["subtasks"] = json.dumps(row["subtasks"])
            row["estimate_minutes"] = "" if task.estimate_minutes is None else str(task.estimate_minutes)
            row["blocked_by"] = ",".join(str(bid) for bid in task.blocked_by)
            row["project"] = task.project or ""
            row["completed_at"] = task.completed_at or ""
            writer.writerow(row)
    return len(items)


def import_json(manager: TaskManager, input_path: Path | str) -> int:
    """Append tasks from a JSON file into the given TaskManager."""
    source = Path(input_path)
    raw = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Import file must contain a JSON array of tasks.")
    count = 0
    id_map: dict[int, int] = {}
    pending_blockers: list[tuple[int, list[int]]] = []
    for item in raw:
        if not isinstance(item, dict) or "title" not in item:
            raise ValueError("Each imported task must be an object with a 'title' field.")
        task = manager.add(
            title=item["title"],
            priority=item.get("priority", "medium"),
            due_date=item.get("due_date"),
            tags=item.get("tags", []),
            notes=item.get("notes", ""),
            recurrence=item.get("recurrence"),
            estimate_minutes=item.get("estimate_minutes"),
            project=item.get("project"),
        )
        if isinstance(item.get("id"), int):
            id_map[item["id"]] = task.id
        if item.get("blocked_by"):
            pending_blockers.append((task.id, [int(bid) for bid in item["blocked_by"]]))
        for sub in item.get("subtasks", []):
            if isinstance(sub, dict) and "title" in sub:
                added = manager.add_subtask(task.id, sub["title"])
                if added and sub.get("done"):
                    manager.set_subtask_done(task.id, len(task.subtasks), done=True)
        logged = int(item.get("logged_minutes", 0) or 0)
        if logged > 0:
            manager.log_time(task.id, logged)
        if item.get("done"):
            task.done = True
            manager._save()
        if item.get("archived"):
            manager.archive(task.id)
        count += 1
    for new_id, old_blockers in pending_blockers:
        for old_bid in old_blockers:
            if old_bid in id_map:
                manager.add_blocker(new_id, id_map[old_bid])
    return count


def import_csv(manager: TaskManager, input_path: Path | str) -> int:
    """Append tasks from a CSV file into the given TaskManager."""
    source = Path(input_path)
    count = 0
    id_map: dict[int, int] = {}
    pending_blockers: list[tuple[int, list[int]]] = []
    with source.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "title" not in reader.fieldnames:
            raise ValueError("CSV import file must contain a 'title' column.")
        for row in reader:
            raw_tags = row.get("tags") or ""
            tags = [part.strip() for part in raw_tags.split(",") if part.strip()]
            raw_subs = (row.get("subtasks") or "").strip()
            subtasks = json.loads(raw_subs) if raw_subs else []
            raw_est = (row.get("estimate_minutes") or "").strip()
            estimate = int(raw_est) if raw_est else None
            raw_logged = (row.get("logged_minutes") or "").strip()
            logged = int(raw_logged) if raw_logged else 0
            raw_blockers = (row.get("blocked_by") or "").strip()
            blockers = [int(p) for p in raw_blockers.split(",") if p.strip()]
            task = manager.add(
                title=row["title"],
                priority=(row.get("priority") or "medium").strip().lower(),
                due_date=row.get("due_date") or None,
                tags=tags,
                notes=row.get("notes") or "",
                recurrence=row.get("recurrence") or None,
                estimate_minutes=estimate,
                project=(row.get("project") or None),
            )
            raw_id = (row.get("id") or "").strip()
            if raw_id.isdigit():
                id_map[int(raw_id)] = task.id
            if blockers:
                pending_blockers.append((task.id, blockers))
            for sub in subtasks:
                if isinstance(sub, dict) and "title" in sub:
                    added = manager.add_subtask(task.id, sub["title"])
                    if added and sub.get("done"):
                        manager.set_subtask_done(task.id, len(task.subtasks), done=True)
            if logged > 0:
                manager.log_time(task.id, logged)
            if _parse_bool(row.get("done", "")):
                task.done = True
                manager._save()
            if _parse_bool(row.get("archived", "")):
                manager.archive(task.id)
            count += 1
    for new_id, old_blockers in pending_blockers:
        for old_bid in old_blockers:
            if old_bid in id_map:
                manager.add_blocker(new_id, id_map[old_bid])
    return count


def export_markdown(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks as a Markdown checklist file and return the exported count."""
    items = list(tasks)
    lines = ["# Tasks", ""]
    for task in items:
        mark = "x" if task.done else " "
        meta = [task.priority]
        if task.due_date:
            meta.append(f"due:{task.due_date}")
        if task.recurrence:
            meta.append(f"every:{task.recurrence}")
        if task.tags:
            meta.append(" ".join(f"#{tag}" for tag in task.tags))
        lines.append(f"- [{mark}] **#{task.id} {task.title}** ({', '.join(meta)})")
        if task.notes:
            lines.append(f"  - _{task.notes}_")
        for sub in task.subtasks:
            sub_mark = "x" if sub.done else " "
            lines.append(f"  - [{sub_mark}] {sub.title}")
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(items)


def export_html(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks as a standalone HTML table report and return the exported count."""
    items = list(tasks)
    rows = []
    for task in items:
        status = "Done" if task.done else "Pending"
        tags = html.escape(", ".join(task.tags) or "-")
        due = html.escape(task.due_date or "-")
        time_info = f"{task.logged_minutes}m / {task.estimate_minutes}m" if task.estimate_minutes is not None else f"{task.logged_minutes}m"
        rows.append(
            "<tr>"
            f"<td>#{task.id}</td>"
            f"<td>{html.escape(task.title)}</td>"
            f"<td>{status}</td>"
            f"<td>{html.escape(task.priority)}</td>"
            f"<td>{due}</td>"
            f"<td>{tags}</td>"
            f"<td>{html.escape(time_info)}</td>"
            "</tr>"
        )
    doc = (
        "<!doctype html>\n"
        "<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Task Report</title>"
        "<style>body{font-family:system-ui,sans-serif;margin:2rem}"
        "table{border-collapse:collapse;width:100%}"
        "th,td{border:1px solid #d0d7de;padding:.5rem .75rem;text-align:left}"
        "th{background:#f6f8fa}</style></head>"
        "<body><h1>Tasks</h1><table><thead><tr>"
        "<th>ID</th><th>Title</th><th>Status</th><th>Priority</th>"
        "<th>Due</th><th>Tags</th><th>Time</th>"
        "</tr></thead><tbody>"
        + "\n".join(rows)
        + "</tbody></table></body></html>\n"
    )
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(doc, encoding="utf-8")
    return len(items)


def export_tsv(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks to a tab-separated values file and return the exported count."""
    items = list(tasks)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, delimiter="\t")
        writer.writeheader()
        for task in items:
            row = asdict(task)
            row["tags"] = ",".join(task.tags)
            row["due_date"] = task.due_date or ""
            row["recurrence"] = task.recurrence or ""
            row["subtasks"] = json.dumps(row["subtasks"])
            row["estimate_minutes"] = "" if task.estimate_minutes is None else str(task.estimate_minutes)
            row["blocked_by"] = ",".join(str(bid) for bid in task.blocked_by)
            row["project"] = task.project or ""
            row["completed_at"] = task.completed_at or ""
            writer.writerow(row)
    return len(items)


def export_org(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks as an Emacs Org-mode outline and return the exported count."""
    items = list(tasks)
    lines = ["#+TITLE: Tasks", ""]
    for task in items:
        state = "DONE" if task.done else "TODO"
        tags = f" :{':'.join(task.tags)}:" if task.tags else ""
        lines.append(f"* {state} [#{task.priority[0].upper()}] {task.title}{tags}")
        if task.due_date:
            lines.append(f"  DEADLINE: <{task.due_date}>")
        if task.notes:
            lines.append(f"  {task.notes}")
        for sub in task.subtasks:
            mark = "X" if sub.done else " "
            lines.append(f"  - [{mark}] {sub.title}")
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(items)


def export_ics(tasks: Iterable[Task], output_path: Path | str) -> int:
    """Write tasks with due dates as an iCalendar (.ics) file."""
    scheduled = [task for task in tasks if task.due_date]
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//project-work//TaskManager//EN",
    ]
    for task in scheduled:
        compact = task.due_date.replace("-", "")
        summary = task.title.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
        status = "COMPLETED" if task.done else "NEEDS-ACTION"
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:task-{task.id}@project-work",
                f"DTSTART;VALUE=DATE:{compact}",
                f"SUMMARY:{summary}",
                f"STATUS:{status}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    return len(scheduled)
