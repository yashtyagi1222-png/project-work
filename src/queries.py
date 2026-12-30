"""Reusable filtering, sorting, and searching helpers for task collections."""

from __future__ import annotations

import re
from typing import Callable, Iterable, List, Optional

from src.validation import (
    normalize_project,
    validate_due_date,
    validate_priority,
    validate_sort_key,
)


def sort_tasks(tasks: Iterable, sort_by: str = "id") -> List:
    """Return tasks sorted by id, priority, or due_date."""
    validate_sort_key(sort_by)
    if sort_by == "priority":
        rank = {"high": 0, "medium": 1, "low": 2}
        return sorted(tasks, key=lambda task: (rank[task.priority], task.id))
    if sort_by == "due_date":
        return sorted(
            tasks,
            key=lambda task: (task.due_date is None, task.due_date or "", task.id),
        )
    return sorted(tasks, key=lambda task: task.id)


def filter_tasks(
    tasks: Iterable,
    *,
    show_done: bool = True,
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    sort_by: str = "id",
    include_archived: bool = False,
    due_before: Optional[str] = None,
    ready_only: bool = False,
    project: Optional[str] = None,
    is_blocked: Optional[Callable[[object], bool]] = None,
) -> List:
    """Filter and sort tasks according to the provided criteria."""
    if priority is not None:
        validate_priority(priority)
    validate_sort_key(sort_by)
    cutoff = validate_due_date(due_before) if due_before is not None else None
    target_project = normalize_project(project) if project is not None else None
    target_tag = tag.strip().lower() if tag is not None else None

    results = list(tasks)
    if not include_archived:
        results = [task for task in results if not task.archived]
    if not show_done:
        results = [task for task in results if not task.done]
    if ready_only:
        results = [
            task
            for task in results
            if not task.done and not (is_blocked(task) if is_blocked else False)
        ]
    if priority is not None:
        results = [task for task in results if task.priority == priority]
    if target_tag is not None:
        results = [task for task in results if target_tag in task.tags]
    if target_project is not None:
        results = [task for task in results if task.project == target_project]
    if cutoff is not None:
        results = [
            task
            for task in results
            if task.due_date is not None and task.due_date <= cutoff
        ]
    return sort_tasks(results, sort_by=sort_by)


def search_tasks(
    tasks: Iterable,
    query: str,
    *,
    use_regex: bool = False,
    tag: Optional[str] = None,
    project: Optional[str] = None,
) -> List:
    """Search tasks by substring or regex across title and notes with optional filters."""
    cleaned = query.strip()
    if not cleaned:
        return []
    target_tag = tag.strip().lower() if tag is not None else None
    target_project = normalize_project(project) if project is not None else None
    pattern = None
    if use_regex:
        try:
            pattern = re.compile(cleaned, re.IGNORECASE)
        except re.error as exc:
            raise ValueError(f"Invalid regular expression: {exc}") from exc
    needle = cleaned.lower()

    matches = []
    for task in tasks:
        if target_tag is not None and target_tag not in task.tags:
            continue
        if target_project is not None and task.project != target_project:
            continue
        if pattern is not None:
            if pattern.search(task.title) or pattern.search(task.notes):
                matches.append(task)
        elif needle in task.title.lower() or needle in task.notes.lower():
            matches.append(task)
    return matches
