"""Core task management logic with JSON file persistence."""

from __future__ import annotations

import calendar
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Sequence

from src.history import record_event
from src.queries import filter_tasks, search_tasks
from src.validation import (
    VALID_PRIORITIES,
    VALID_RECURRENCES,
    VALID_SORT_KEYS,
    normalize_project,
    normalize_tags,
    validate_due_date,
    validate_non_negative_int,
    validate_positive_int,
    validate_priority,
    validate_recurrence,
    validate_sort_key,
    validate_title,
)

DEFAULT_STORE = Path("tasks.json")


def next_due_date(current: Optional[str], recurrence: str) -> str:
    """Calculate the next ISO due date for a recurring task."""
    validate_recurrence(recurrence)
    base = date.fromisoformat(current) if current else date.today()
    if recurrence == "daily":
        return (base + timedelta(days=1)).isoformat()
    if recurrence == "weekly":
        return (base + timedelta(weeks=1)).isoformat()
    month = base.month + 1
    year = base.year + (1 if month > 12 else 0)
    month = 1 if month > 12 else month
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(base.day, last_day)).isoformat()


@dataclass
class Subtask:
    """Represents a checklist item belonging to a task."""

    title: str
    done: bool = False

    def __post_init__(self) -> None:
        self.title = validate_title(self.title)


@dataclass
class Task:
    """Represents a single task item."""

    id: int
    title: str
    done: bool = False
    priority: str = "medium"
    due_date: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    archived: bool = False
    recurrence: Optional[str] = None
    subtasks: List[Subtask] = field(default_factory=list)
    estimate_minutes: Optional[int] = None
    logged_minutes: int = 0
    blocked_by: List[int] = field(default_factory=list)
    project: Optional[str] = None
    created_at: str = ""
    completed_at: Optional[str] = None

    def __post_init__(self) -> None:
        validate_priority(self.priority)
        self.due_date = validate_due_date(self.due_date)
        self.tags = normalize_tags(self.tags)
        self.notes = self.notes.strip() if self.notes else ""
        self.recurrence = validate_recurrence(self.recurrence)
        if self.estimate_minutes is not None:
            validate_non_negative_int(self.estimate_minutes, "estimate_minutes")
        validate_non_negative_int(self.logged_minutes, "logged_minutes")
        self.project = normalize_project(self.project)
        self.blocked_by = sorted({int(bid) for bid in (self.blocked_by or []) if int(bid) != self.id})
        self.subtasks = [
            item if isinstance(item, Subtask) else Subtask(**item)
            for item in (self.subtasks or [])
        ]
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


class TaskManager:
    """Manages loading, modifying, and saving tasks."""

    def __init__(
        self,
        store_path: Path | str = DEFAULT_STORE,
        history_path: Optional[Path | str] = None,
    ) -> None:
        self.store_path = Path(store_path)
        self.history_path = Path(history_path) if history_path is not None else None
        self.tasks: List[Task] = self._load()

    def _record(self, event: str, task_id: Optional[int] = None, detail: str = "") -> None:
        if self.history_path is not None:
            record_event(self.history_path, event, task_id=task_id, detail=detail)

    def _load(self) -> List[Task]:
        if not self.store_path.exists():
            return []
        raw = json.loads(self.store_path.read_text(encoding="utf-8"))
        return [Task(**item) for item in raw]

    def _save(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps([asdict(task) for task in self.tasks], indent=2) + "\n"
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.store_path.parent),
            prefix=f".{self.store_path.name}.",
            suffix=".tmp",
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp_name, self.store_path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    def add(
        self,
        title: str,
        priority: str = "medium",
        due_date: Optional[str] = None,
        tags: Optional[Sequence[str]] = None,
        notes: str = "",
        recurrence: Optional[str] = None,
        estimate_minutes: Optional[int] = None,
        project: Optional[str] = None,
    ) -> Task:
        cleaned = validate_title(title)
        next_id = max((task.id for task in self.tasks), default=0) + 1
        task = Task(
            id=next_id,
            title=cleaned,
            priority=priority,
            due_date=due_date,
            tags=list(tags) if tags else [],
            notes=notes,
            recurrence=recurrence,
            estimate_minutes=estimate_minutes,
            project=project,
        )
        self.tasks.append(task)
        self._save()
        self._record("added", task.id, task.title)
        return task

    def list_tasks(
        self,
        show_done: bool = True,
        priority: Optional[str] = None,
        tag: Optional[str] = None,
        sort_by: str = "id",
        include_archived: bool = False,
        due_before: Optional[str] = None,
        ready_only: bool = False,
        project: Optional[str] = None,
    ) -> List[Task]:
        return filter_tasks(
            self.tasks,
            show_done=show_done,
            priority=priority,
            tag=tag,
            sort_by=sort_by,
            include_archived=include_archived,
            due_before=due_before,
            ready_only=ready_only,
            project=project,
            is_blocked=self.is_blocked,
        )

    def edit(
        self,
        task_id: int,
        title: Optional[str] = None,
        priority: Optional[str] = None,
        due_date: Optional[str] = None,
        tags: Optional[Sequence[str]] = None,
        notes: Optional[str] = None,
        recurrence: Optional[str] = None,
        estimate_minutes: Optional[int] = None,
        project: Optional[str] = None,
    ) -> Optional[Task]:
        if priority is not None:
            validate_priority(priority)
        validated_due = validate_due_date(due_date) if due_date is not None else None
        validated_recur = validate_recurrence(recurrence) if recurrence is not None else None
        if estimate_minutes is not None:
            validate_non_negative_int(estimate_minutes, "estimate_minutes")
        validated_project = normalize_project(project) if project is not None else None
        for task in self.tasks:
            if task.id == task_id:
                if title is not None:
                    task.title = validate_title(title)
                if priority is not None:
                    task.priority = priority
                if due_date is not None:
                    task.due_date = validated_due
                if tags is not None:
                    task.tags = normalize_tags(tags)
                if notes is not None:
                    task.notes = notes.strip()
                if recurrence is not None:
                    task.recurrence = validated_recur
                if estimate_minutes is not None:
                    task.estimate_minutes = estimate_minutes
                if project is not None:
                    task.project = validated_project
                self._save()
                self._record("edited", task.id, task.title)
                return task
        return None

    def complete(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                was_done = task.done
                task.done = True
                if not was_done:
                    task.completed_at = datetime.now(timezone.utc).isoformat()
                if not was_done and task.recurrence:
                    next_id = max((item.id for item in self.tasks), default=0) + 1
                    follow_up = Task(
                        id=next_id,
                        title=task.title,
                        priority=task.priority,
                        due_date=next_due_date(task.due_date, task.recurrence),
                        tags=list(task.tags),
                        notes=task.notes,
                        recurrence=task.recurrence,
                        subtasks=[Subtask(title=sub.title) for sub in task.subtasks],
                        estimate_minutes=task.estimate_minutes,
                        project=task.project,
                    )
                    self.tasks.append(follow_up)
                self._save()
                self._record("completed", task.id, task.title)
                return task
        return None

    def reopen(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                task.done = False
                task.completed_at = None
                self._save()
                self._record("reopened", task.id, task.title)
                return task
        return None

    def delete(self, task_id: int) -> bool:
        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                title = task.title
                del self.tasks[index]
                self._save()
                self._record("deleted", task_id, title)
                return True
        return False

    def search(self, query: str) -> List[Task]:
        return search_tasks(self.tasks, query)

    def find(
        self,
        query: str,
        *,
        use_regex: bool = False,
        tag: Optional[str] = None,
        project: Optional[str] = None,
    ) -> List[Task]:
        return search_tasks(
            self.tasks,
            query,
            use_regex=use_regex,
            tag=tag,
            project=project,
        )

    def archive(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                task.archived = True
                self._save()
                self._record("archived", task.id, task.title)
                return task
        return None

    def unarchive(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                task.archived = False
                self._save()
                return task
        return None

    def archive_completed(self) -> int:
        count = 0
        for task in self.tasks:
            if task.done and not task.archived:
                task.archived = True
                count += 1
        if count:
            self._save()
        return count

    def clear_completed(self) -> int:
        before = len(self.tasks)
        self.tasks = [task for task in self.tasks if not task.done]
        removed = before - len(self.tasks)
        if removed:
            self._save()
        return removed

    def stats(self) -> dict:
        completed = sum(1 for task in self.tasks if task.done)
        pending = len(self.tasks) - completed
        archived = sum(1 for task in self.tasks if task.archived)
        total_estimate = sum(task.estimate_minutes or 0 for task in self.tasks)
        total_logged = sum(task.logged_minutes for task in self.tasks)
        by_priority = {level: 0 for level in VALID_PRIORITIES}
        for task in self.tasks:
            by_priority[task.priority] += 1
        return {
            "total": len(self.tasks),
            "completed": completed,
            "pending": pending,
            "archived": archived,
            "total_estimate_minutes": total_estimate,
            "total_logged_minutes": total_logged,
            "by_priority": by_priority,
        }

    def overdue(self, as_of: Optional[str] = None) -> List[Task]:
        cutoff = validate_due_date(as_of) if as_of is not None else date.today().isoformat()
        results = [
            task
            for task in self.tasks
            if not task.done
            and not task.archived
            and task.due_date is not None
            and task.due_date < cutoff
        ]
        return sorted(results, key=lambda task: (task.due_date or "", task.id))

    def due_soon(self, days: int = 7, as_of: Optional[str] = None) -> List[Task]:
        validate_non_negative_int(days, "days")
        start_str = validate_due_date(as_of) if as_of is not None else date.today().isoformat()
        start = date.fromisoformat(start_str)
        end_str = (start + timedelta(days=days)).isoformat()
        results = [
            task
            for task in self.tasks
            if not task.done
            and not task.archived
            and task.due_date is not None
            and start_str <= task.due_date <= end_str
        ]
        return sorted(results, key=lambda task: (task.due_date or "", task.id))

    def get(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def tag_counts(self, include_archived: bool = False) -> dict:
        counts: dict[str, int] = {}
        for task in self.tasks:
            if not include_archived and task.archived:
                continue
            for tag in task.tags:
                counts[tag] = counts.get(tag, 0) + 1
        return dict(sorted(counts.items()))

    def project_counts(self, include_archived: bool = False) -> dict:
        counts: dict[str, int] = {}
        for task in self.tasks:
            if not include_archived and task.archived:
                continue
            if task.project:
                counts[task.project] = counts.get(task.project, 0) + 1
        return dict(sorted(counts.items()))

    def add_subtask(self, task_id: int, title: str) -> Optional[Subtask]:
        task = self.get(task_id)
        if task is None:
            return None
        subtask = Subtask(title=title)
        task.subtasks.append(subtask)
        self._save()
        return subtask

    def set_subtask_done(self, task_id: int, index: int, done: bool = True) -> Optional[Subtask]:
        task = self.get(task_id)
        if task is None or index < 1 or index > len(task.subtasks):
            return None
        subtask = task.subtasks[index - 1]
        subtask.done = done
        self._save()
        return subtask

    def remove_subtask(self, task_id: int, index: int) -> bool:
        task = self.get(task_id)
        if task is None or index < 1 or index > len(task.subtasks):
            return False
        del task.subtasks[index - 1]
        self._save()
        return True

    def duplicate(self, task_id: int) -> Optional[Task]:
        source = self.get(task_id)
        if source is None:
            return None
        next_id = max((item.id for item in self.tasks), default=0) + 1
        clone = Task(
            id=next_id,
            title=source.title,
            priority=source.priority,
            due_date=source.due_date,
            tags=list(source.tags),
            notes=source.notes,
            recurrence=source.recurrence,
            subtasks=[Subtask(title=sub.title) for sub in source.subtasks],
            estimate_minutes=source.estimate_minutes,
            project=source.project,
        )
        self.tasks.append(clone)
        self._save()
        return clone

    def add_tag(self, task_id: int, tag: str) -> Optional[Task]:
        task = self.get(task_id)
        if task is None:
            return None
        cleaned = tag.strip().lower()
        if not cleaned:
            raise ValueError("Tag cannot be empty.")
        if cleaned not in task.tags:
            task.tags.append(cleaned)
            self._save()
        return task

    def remove_tag(self, task_id: int, tag: str) -> Optional[Task]:
        task = self.get(task_id)
        if task is None:
            return None
        cleaned = tag.strip().lower()
        if cleaned in task.tags:
            task.tags.remove(cleaned)
            self._save()
        return task

    def log_time(self, task_id: int, minutes: int) -> Optional[Task]:
        validate_positive_int(minutes, "minutes")
        task = self.get(task_id)
        if task is None:
            return None
        task.logged_minutes += minutes
        self._save()
        return task

    def is_blocked(self, task: Task) -> bool:
        for blocker_id in task.blocked_by:
            blocker = self.get(blocker_id)
            if blocker is not None and not blocker.done:
                return True
        return False

    def _depends_on(self, start_id: int, target_id: int) -> bool:
        visited = set()
        stack = [start_id]
        while stack:
            current_id = stack.pop()
            if current_id == target_id:
                return True
            if current_id in visited:
                continue
            visited.add(current_id)
            current = self.get(current_id)
            if current is not None:
                stack.extend(current.blocked_by)
        return False

    def add_blocker(self, task_id: int, blocker_id: int) -> Optional[Task]:
        task = self.get(task_id)
        if task is None:
            return None
        if task_id == blocker_id:
            raise ValueError("A task cannot block itself.")
        if self.get(blocker_id) is None:
            raise ValueError(f"Blocker task #{blocker_id} not found.")
        if self._depends_on(blocker_id, task_id):
            raise ValueError(
                f"Adding blocker #{blocker_id} to #{task_id} would create a dependency cycle."
            )
        if blocker_id not in task.blocked_by:
            task.blocked_by.append(blocker_id)
            task.blocked_by.sort()
            self._save()
        return task

    def remove_blocker(self, task_id: int, blocker_id: int) -> Optional[Task]:
        task = self.get(task_id)
        if task is None:
            return None
        if blocker_id in task.blocked_by:
            task.blocked_by.remove(blocker_id)
            self._save()
        return task

    def bulk_complete(self, task_ids: Sequence[int]) -> List[int]:
        completed_ids: List[int] = []
        for task_id in task_ids:
            task = self.complete(task_id)
            if task is not None:
                completed_ids.append(task.id)
        return completed_ids

    def bulk_archive(self, task_ids: Sequence[int]) -> List[int]:
        archived_ids: List[int] = []
        for task_id in task_ids:
            task = self.archive(task_id)
            if task is not None:
                archived_ids.append(task.id)
        return archived_ids

    def bulk_add_tag(self, task_ids: Sequence[int], tag: str) -> List[int]:
        updated_ids: List[int] = []
        for task_id in task_ids:
            task = self.add_tag(task_id, tag)
            if task is not None:
                updated_ids.append(task.id)
        return updated_ids

    def bulk_remove_tag(self, task_ids: Sequence[int], tag: str) -> List[int]:
        updated_ids: List[int] = []
        for task_id in task_ids:
            task = self.remove_tag(task_id, tag)
            if task is not None:
                updated_ids.append(task.id)
        return updated_ids

    def bulk_delete(self, task_ids: Sequence[int]) -> List[int]:
        deleted_ids: List[int] = []
        for task_id in task_ids:
            if self.delete(task_id):
                deleted_ids.append(task_id)
        return deleted_ids
