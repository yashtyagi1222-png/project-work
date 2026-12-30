"""Output formatting helpers for the task manager CLI."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Iterable, Mapping

from src.colors import PRIORITY_COLORS, colorize
from src.task_manager import Task


def format_task(task: Task, use_color: bool = False) -> str:
    """Format a task as a compact single-line string."""
    status = "x" if task.done else " "
    extras = []
    if task.archived:
        extras.append("archived")
    if task.project:
        extras.append(f"@{task.project}")
    if task.due_date:
        extras.append(f"due:{task.due_date}")
    if task.recurrence:
        extras.append(f"every:{task.recurrence}")
    if task.estimate_minutes is not None or task.logged_minutes:
        est = f"/{task.estimate_minutes}m" if task.estimate_minutes is not None else ""
        extras.append(f"time:{task.logged_minutes}m{est}")
    if task.blocked_by:
        blockers = ",".join(f"#{bid}" for bid in task.blocked_by)
        extras.append(f"blocked:{blockers}")
    if task.subtasks:
        done_count = sum(1 for sub in task.subtasks if sub.done)
        extras.append(f"sub:{done_count}/{len(task.subtasks)}")
    if task.tags:
        extras.append(" ".join(f"#{tag}" for tag in task.tags))
    suffix = f" [{' '.join(extras)}]" if extras else ""
    priority_label = colorize(
        task.priority, PRIORITY_COLORS.get(task.priority, ""), enabled=use_color
    )
    return f"[{status}] #{task.id} ({priority_label}): {task.title}{suffix}"


def format_task_detail(task: Task) -> str:
    """Format a task with all metadata fields across multiple lines."""
    blockers = ", ".join(f"#{bid}" for bid in task.blocked_by) if task.blocked_by else "-"
    estimate = f"{task.estimate_minutes}m" if task.estimate_minutes is not None else "-"
    lines = [
        f"ID: #{task.id}",
        f"Title: {task.title}",
        f"Status: {'completed' if task.done else 'pending'}",
        f"Priority: {task.priority}",
        f"Project: {task.project or '-'}",
        f"Due date: {task.due_date or '-'}",
        f"Recurrence: {task.recurrence or '-'}",
        f"Estimate: {estimate}",
        f"Logged: {task.logged_minutes}m",
        f"Blocked by: {blockers}",
        f"Tags: {', '.join(task.tags) if task.tags else '-'}",
        f"Archived: {'yes' if task.archived else 'no'}",
        f"Notes: {task.notes or '-'}",
        f"Created: {task.created_at}",
    ]
    if task.subtasks:
        lines.append("Subtasks:")
        for index, sub in enumerate(task.subtasks, start=1):
            mark = "x" if sub.done else " "
            lines.append(f"  {index}. [{mark}] {sub.title}")
    return "\n".join(lines)


def format_stats(summary: Mapping[str, object]) -> str:
    """Format summary statistics as plain text lines."""
    lines = [
        f"Total: {summary['total']}",
        f"Completed: {summary['completed']}",
        f"Pending: {summary['pending']}",
        f"Archived: {summary.get('archived', 0)}",
        f"Estimated: {summary.get('total_estimate_minutes', 0)}m",
        f"Logged: {summary.get('total_logged_minutes', 0)}m",
    ]
    by_priority = summary.get("by_priority", {})
    if isinstance(by_priority, Mapping):
        for level, count in by_priority.items():
            lines.append(f"Priority ({level}): {count}")
    return "\n".join(lines)


def format_tags(counts: Mapping[str, int]) -> str:
    """Format tag counts as plain text lines."""
    if not counts:
        return "No tags found."
    return "\n".join(f"#{tag}: {count}" for tag, count in counts.items())


def format_projects(counts: Mapping[str, int]) -> str:
    """Format project counts as plain text lines."""
    if not counts:
        return "No projects found."
    return "\n".join(f"@{project}: {count}" for project, count in counts.items())


def format_report(report: Mapping[str, object]) -> str:
    """Format a productivity report as plain text lines."""
    lines = [
        f"Total: {report['total']} ({report['completion_rate_pct']}% complete)",
        f"Completed: {report['completed']} | Pending: {report['pending']} | Archived: {report['archived']}",
        f"Blocked: {report['blocked']} | Overdue: {report['overdue']}",
        f"Time: {report['total_logged_minutes']}m logged / {report['total_estimate_minutes']}m estimated",
    ]
    by_project = report.get("by_project", {})
    if isinstance(by_project, Mapping) and by_project:
        lines.append("Projects:")
        for name, data in by_project.items():
            if isinstance(data, Mapping):
                lines.append(
                    f"  {name}: {data['completed']}/{data['total']} completed"
                )
    return "\n".join(lines)


def format_agenda(agenda: Mapping[str, Iterable[Task]], use_color: bool = False) -> str:
    """Format grouped agenda buckets as plain text."""
    labels = (
        ("overdue", "Overdue"),
        ("today", "Today"),
        ("upcoming", "Upcoming"),
        ("later", "Later"),
        ("unscheduled", "Unscheduled"),
    )
    sections = []
    for key, title in labels:
        items = list(agenda.get(key, []))
        if not items:
            continue
        block = [f"{title} ({len(items)}):"]
        for task in items:
            block.append(f"  {format_task(task, use_color=use_color)}")
        sections.append("\n".join(block))
    return "\n\n".join(sections) if sections else "No pending tasks."


def format_dependency_summary(summary: Mapping[str, object]) -> str:
    """Format dependency graph metrics as plain text."""
    roots = ", ".join(f"#{i}" for i in summary.get("roots", [])) or "-"
    leaves = ", ".join(f"#{i}" for i in summary.get("leaves", [])) or "-"
    blocked = ", ".join(f"#{i}" for i in summary.get("blocked", [])) or "-"
    return (
        f"Max depth: {summary.get('max_depth', 0)}\n"
        f"Roots: {roots}\n"
        f"Leaves: {leaves}\n"
        f"Blocked: {blocked}"
    )


def format_views(views: Mapping[str, Mapping[str, object]]) -> str:
    """Format saved filter presets as plain text."""
    if not views:
        return "No views saved."
    lines = []
    for name, cfg in sorted(views.items()):
        parts = [f"sort={cfg.get('sort_by', 'id')}"]
        if cfg.get("priority"):
            parts.append(f"priority={cfg['priority']}")
        if cfg.get("project"):
            parts.append(f"project={cfg['project']}")
        if cfg.get("tag"):
            parts.append(f"tag={cfg['tag']}")
        if cfg.get("ready_only"):
            parts.append("ready")
        lines.append(f"{name}: {', '.join(parts)}")
    return "\n".join(lines)


def format_board(
    todo: Iterable[Task],
    blocked: Iterable[Task],
    done: Iterable[Task],
) -> str:
    """Format tasks as a simple text Kanban board."""
    columns = (("TODO", list(todo)), ("BLOCKED", list(blocked)), ("DONE", list(done)))
    blocks = []
    for heading, items in columns:
        lines = [f"== {heading} ({len(items)}) =="]
        if not items:
            lines.append("  (empty)")
        else:
            for task in items:
                lines.append(f"  {format_task(task)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def format_json_tasks(tasks: Iterable[Task]) -> str:
    """Serialize tasks as pretty-printed JSON."""
    return json.dumps([asdict(task) for task in tasks], indent=2)
