"""Analytics and productivity reporting helpers."""

from __future__ import annotations

from typing import Optional

from src.task_manager import TaskManager
from src.validation import VALID_PRIORITIES


def build_report(manager: TaskManager, as_of: Optional[str] = None) -> dict:
    """Compute a comprehensive summary report for all tasks."""
    tasks = manager.tasks
    total = len(tasks)
    completed = sum(1 for task in tasks if task.done)
    pending = total - completed
    archived = sum(1 for task in tasks if task.archived)
    blocked = sum(
        1 for task in tasks if not task.done and not task.archived and manager.is_blocked(task)
    )
    overdue_count = len(manager.overdue(as_of=as_of))
    completion_rate = round((completed / total) * 100.0, 1) if total else 0.0

    total_estimate = sum(task.estimate_minutes or 0 for task in tasks)
    total_logged = sum(task.logged_minutes for task in tasks)
    by_priority = {level: 0 for level in VALID_PRIORITIES}
    by_project: dict[str, dict[str, int]] = {}
    for task in tasks:
        by_priority[task.priority] += 1
        key = task.project or "(none)"
        entry = by_project.setdefault(key, {"total": 0, "completed": 0, "pending": 0})
        entry["total"] += 1
        if task.done:
            entry["completed"] += 1
        else:
            entry["pending"] += 1

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "archived": archived,
        "blocked": blocked,
        "overdue": overdue_count,
        "completion_rate_pct": completion_rate,
        "total_estimate_minutes": total_estimate,
        "total_logged_minutes": total_logged,
        "by_priority": by_priority,
        "by_project": dict(sorted(by_project.items())),
    }
