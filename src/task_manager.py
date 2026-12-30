"""Core task management logic with JSON file persistence."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import List, Optional, Sequence

DEFAULT_STORE = Path("tasks.json")
VALID_PRIORITIES = ("low", "medium", "high")


def _validate_due_date(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(
            f"Invalid due date '{value}'. Use YYYY-MM-DD format."
        ) from exc
    return cleaned


def _normalize_tags(tags: Optional[Sequence[str]]) -> List[str]:
    if not tags:
        return []
    seen = set()
    normalized: List[str] = []
    for raw in tags:
        tag = raw.strip().lower()
        if tag and tag not in seen:
            seen.add(tag)
            normalized.append(tag)
    return normalized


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
    created_at: str = ""

    def __post_init__(self) -> None:
        if self.priority not in VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{self.priority}'. Choose from: {', '.join(VALID_PRIORITIES)}."
            )
        self.due_date = _validate_due_date(self.due_date)
        self.tags = _normalize_tags(self.tags)
        self.notes = self.notes.strip() if self.notes else ""
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


class TaskManager:
    """Manages loading, modifying, and saving tasks."""

    def __init__(self, store_path: Path | str = DEFAULT_STORE) -> None:
        self.store_path = Path(store_path)
        self.tasks: List[Task] = self._load()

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
    ) -> Task:
        cleaned = title.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        next_id = max((task.id for task in self.tasks), default=0) + 1
        task = Task(
            id=next_id,
            title=cleaned,
            priority=priority,
            due_date=due_date,
            tags=list(tags) if tags else [],
            notes=notes,
        )
        self.tasks.append(task)
        self._save()
        return task

    def list_tasks(
        self,
        show_done: bool = True,
        priority: Optional[str] = None,
        tag: Optional[str] = None,
        sort_by: str = "id",
        include_archived: bool = False,
        due_before: Optional[str] = None,
    ) -> List[Task]:
        if priority is not None and priority not in VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{priority}'. Choose from: {', '.join(VALID_PRIORITIES)}."
            )
        if sort_by not in ("id", "priority", "due_date"):
            raise ValueError(
                f"Invalid sort key '{sort_by}'. Choose from: id, priority, due_date."
            )
        cutoff = _validate_due_date(due_before) if due_before is not None else None
        results = list(self.tasks)
        if not include_archived:
            results = [task for task in results if not task.archived]
        if not show_done:
            results = [task for task in results if not task.done]
        if priority is not None:
            results = [task for task in results if task.priority == priority]
        if tag is not None:
            target = tag.strip().lower()
            results = [task for task in results if target in task.tags]
        if cutoff is not None:
            results = [
                task
                for task in results
                if task.due_date is not None and task.due_date <= cutoff
            ]
        if sort_by == "priority":
            rank = {"high": 0, "medium": 1, "low": 2}
            return sorted(results, key=lambda task: (rank[task.priority], task.id))
        if sort_by == "due_date":
            return sorted(
                results,
                key=lambda task: (task.due_date is None, task.due_date or "", task.id),
            )
        return sorted(results, key=lambda task: task.id)

    def edit(
        self,
        task_id: int,
        title: Optional[str] = None,
        priority: Optional[str] = None,
        due_date: Optional[str] = None,
        tags: Optional[Sequence[str]] = None,
        notes: Optional[str] = None,
    ) -> Optional[Task]:
        if priority is not None and priority not in VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{priority}'. Choose from: {', '.join(VALID_PRIORITIES)}."
            )
        validated_due = _validate_due_date(due_date) if due_date is not None else None
        for task in self.tasks:
            if task.id == task_id:
                if title is not None:
                    cleaned = title.strip()
                    if not cleaned:
                        raise ValueError("Task title cannot be empty.")
                    task.title = cleaned
                if priority is not None:
                    task.priority = priority
                if due_date is not None:
                    task.due_date = validated_due
                if tags is not None:
                    task.tags = _normalize_tags(tags)
                if notes is not None:
                    task.notes = notes.strip()
                self._save()
                return task
        return None

    def complete(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                task.done = True
                self._save()
                return task
        return None

    def reopen(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                task.done = False
                self._save()
                return task
        return None

    def delete(self, task_id: int) -> bool:
        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                del self.tasks[index]
                self._save()
                return True
        return False

    def search(self, query: str) -> List[Task]:
        needle = query.strip().lower()
        if not needle:
            return []
        return [
            task
            for task in self.tasks
            if needle in task.title.lower() or needle in task.notes.lower()
        ]

    def archive(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                task.archived = True
                self._save()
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
        by_priority = {level: 0 for level in VALID_PRIORITIES}
        for task in self.tasks:
            by_priority[task.priority] += 1
        return {
            "total": len(self.tasks),
            "completed": completed,
            "pending": pending,
            "archived": archived,
            "by_priority": by_priority,
        }

    def overdue(self, as_of: Optional[str] = None) -> List[Task]:
        cutoff = _validate_due_date(as_of) if as_of is not None else date.today().isoformat()
        results = [
            task
            for task in self.tasks
            if not task.done
            and not task.archived
            and task.due_date is not None
            and task.due_date < cutoff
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
