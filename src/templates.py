"""Reusable JSON task template storage and instantiation helpers."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Dict, Optional

from src.task_manager import Task, TaskManager
from src.validation import normalize_project, normalize_tags, validate_priority, validate_recurrence, validate_title

DEFAULT_TEMPLATES_PATH = Path("task_templates.json")


def _normalize_name(name: str) -> str:
    cleaned = name.strip().lower()
    if not cleaned:
        raise ValueError("Template name cannot be empty.")
    return cleaned


def load_templates(path: Path | str = DEFAULT_TEMPLATES_PATH) -> Dict[str, dict]:
    """Load saved templates from disk, returning an empty mapping if missing."""
    file_path = Path(path)
    if not file_path.exists():
        return {}
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Templates file must contain a JSON object.")
    return raw


def _save_templates(templates: Dict[str, dict], path: Path | str) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(templates, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def save_template(
    name: str,
    task: Task,
    path: Path | str = DEFAULT_TEMPLATES_PATH,
) -> dict:
    """Save a task as a named reusable template."""
    key = _normalize_name(name)
    templates = load_templates(path)
    blueprint = {
        "title": validate_title(task.title),
        "priority": validate_priority(task.priority),
        "tags": normalize_tags(task.tags),
        "notes": task.notes,
        "recurrence": validate_recurrence(task.recurrence),
        "estimate_minutes": task.estimate_minutes,
        "project": normalize_project(task.project),
        "subtasks": [{"title": sub.title, "done": False} for sub in task.subtasks],
    }
    templates[key] = blueprint
    _save_templates(templates, path)
    return blueprint


def apply_template(
    manager: TaskManager,
    name: str,
    title: Optional[str] = None,
    due_date: Optional[str] = None,
    path: Path | str = DEFAULT_TEMPLATES_PATH,
) -> Task:
    """Create a new task from a saved template with optional title/due overrides."""
    key = _normalize_name(name)
    templates = load_templates(path)
    if key not in templates:
        raise ValueError(f"Template '{key}' not found.")
    data = templates[key]
    task = manager.add(
        title=title if title is not None else data["title"],
        priority=data.get("priority", "medium"),
        due_date=due_date,
        tags=data.get("tags", []),
        notes=data.get("notes", ""),
        recurrence=data.get("recurrence"),
        estimate_minutes=data.get("estimate_minutes"),
        project=data.get("project"),
    )
    for sub in data.get("subtasks", []):
        if isinstance(sub, dict) and "title" in sub:
            manager.add_subtask(task.id, sub["title"])
    return task


def delete_template(name: str, path: Path | str = DEFAULT_TEMPLATES_PATH) -> bool:
    """Delete a saved template by name, returning True if it existed."""
    key = _normalize_name(name)
    templates = load_templates(path)
    if key not in templates:
        return False
    del templates[key]
    _save_templates(templates, path)
    return True
