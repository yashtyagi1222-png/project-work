"""Analytics and productivity reporting helpers."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from src.task_manager import TaskManager
from src.validation import VALID_PRIORITIES, validate_due_date, validate_non_negative_int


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


def build_agenda(
    manager: TaskManager,
    as_of: Optional[str] = None,
    days: int = 7,
) -> dict:
    """Group pending, non-archived tasks into agenda time buckets."""
    validate_non_negative_int(days, "days")
    today_str = validate_due_date(as_of) if as_of is not None else date.today().isoformat()
    today = date.fromisoformat(today_str)
    window_end = (today + timedelta(days=days)).isoformat()
    buckets: dict[str, list] = {
        "overdue": [],
        "today": [],
        "upcoming": [],
        "later": [],
        "unscheduled": [],
    }
    for task in manager.list_tasks(show_done=False, include_archived=False, sort_by="due_date"):
        if task.due_date is None:
            buckets["unscheduled"].append(task)
        elif task.due_date < today_str:
            buckets["overdue"].append(task)
        elif task.due_date == today_str:
            buckets["today"].append(task)
        elif task.due_date <= window_end:
            buckets["upcoming"].append(task)
        else:
            buckets["later"].append(task)
    return buckets


def completion_by_date(manager: TaskManager) -> dict:
    """Count completed tasks grouped by ISO completion date (YYYY-MM-DD)."""
    counts: dict[str, int] = {}
    for task in manager.tasks:
        if task.done and task.completed_at:
            day = task.completed_at[:10]
            counts[day] = counts.get(day, 0) + 1
    return dict(sorted(counts.items()))


def dependency_summary(manager: TaskManager) -> dict:
    """Summarize task dependency structure: roots, leaves, blocked, and max depth."""
    active = manager.list_tasks(include_archived=False)
    active_ids = {task.id for task in active}
    dependents: dict[int, list[int]] = {task.id: [] for task in active}
    for task in active:
        for bid in task.blocked_by:
            if bid in active_ids:
                dependents[bid].append(task.id)

    roots = sorted(
        task.id for task in active if not any(bid in active_ids for bid in task.blocked_by)
    )
    leaves = sorted(tid for tid, deps in dependents.items() if not deps)
    blocked = sorted(task.id for task in active if not task.done and manager.is_blocked(task))

    memo: dict[int, int] = {}

    def depth(tid: int, seen: set[int]) -> int:
        if tid in memo:
            return memo[tid]
        if tid in seen:
            return 0
        task = manager.get(tid)
        if task is None:
            return 0
        seen.add(tid)
        parents = [bid for bid in task.blocked_by if bid in active_ids]
        val = 1 + max((depth(pid, seen) for pid in parents), default=0)
        seen.remove(tid)
        memo[tid] = val
        return val

    max_depth = max((depth(task.id, set()) for task in active), default=0)
    return {
        "roots": roots,
        "leaves": leaves,
        "blocked": blocked,
        "max_depth": max_depth,
    }
