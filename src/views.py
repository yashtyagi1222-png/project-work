"""Saved filter presets (views) stored in JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

from src.validation import normalize_project, validate_priority, validate_sort_key

DEFAULT_VIEWS_PATH = Path("task_views.json")


def _normalize_view_name(name: str) -> str:
    cleaned = name.strip().lower()
    if not cleaned:
        raise ValueError("View name cannot be empty.")
    return cleaned


def load_views(path: Path | str = DEFAULT_VIEWS_PATH) -> Dict[str, dict]:
    """Load saved views from disk, returning an empty mapping if missing."""
    file_path = Path(path)
    if not file_path.exists():
        return {}
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Views file must contain a JSON object.")
    return raw


def _save_views(views: Dict[str, dict], path: Path | str) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(views, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def save_view(
    name: str,
    *,
    pending: bool = False,
    ready: bool = False,
    archived: bool = False,
    priority: Optional[str] = None,
    tag: Optional[str] = None,
    project: Optional[str] = None,
    sort_by: str = "id",
    due_before: Optional[str] = None,
    path: Path | str = DEFAULT_VIEWS_PATH,
) -> dict:
    """Persist a named filter view."""
    key = _normalize_view_name(name)
    if priority is not None:
        validate_priority(priority)
    validate_sort_key(sort_by)
    preset = {
        "show_done": not pending,
        "ready_only": bool(ready),
        "include_archived": bool(archived),
        "priority": priority,
        "tag": tag.strip().lower() if tag else None,
        "project": normalize_project(project) if project else None,
        "sort_by": sort_by,
        "due_before": due_before,
    }
    views = load_views(path)
    views[key] = preset
    _save_views(views, path)
    return preset


def get_view(name: str, path: Path | str = DEFAULT_VIEWS_PATH) -> dict:
    """Return a saved filter view by name or raise ValueError if missing."""
    key = _normalize_view_name(name)
    views = load_views(path)
    if key not in views:
        raise ValueError(f"View '{key}' not found.")
    return views[key]


def delete_view(name: str, path: Path | str = DEFAULT_VIEWS_PATH) -> bool:
    """Delete a saved view by name, returning True if it existed."""
    key = _normalize_view_name(name)
    views = load_views(path)
    if key not in views:
        return False
    del views[key]
    _save_views(views, path)
    return True
