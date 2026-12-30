"""Validation and normalization helpers for task fields."""

from __future__ import annotations

from datetime import date
from typing import List, Optional, Sequence

VALID_PRIORITIES = ("low", "medium", "high")
VALID_SORT_KEYS = ("id", "priority", "due_date")
VALID_RECURRENCES = ("daily", "weekly", "monthly")


def validate_title(title: str) -> str:
    """Return a stripped non-empty task or subtask title."""
    cleaned = title.strip()
    if not cleaned:
        raise ValueError("Task title cannot be empty.")
    return cleaned


def validate_priority(priority: str) -> str:
    """Validate that priority is one of the allowed levels."""
    if priority not in VALID_PRIORITIES:
        raise ValueError(
            f"Invalid priority '{priority}'. Choose from: {', '.join(VALID_PRIORITIES)}."
        )
    return priority


def validate_sort_key(sort_by: str) -> str:
    """Validate that sort_by is a supported sort column."""
    if sort_by not in VALID_SORT_KEYS:
        raise ValueError(
            f"Invalid sort key '{sort_by}'. Choose from: {', '.join(VALID_SORT_KEYS)}."
        )
    return sort_by


def validate_due_date(value: Optional[str]) -> Optional[str]:
    """Validate an optional ISO date string in YYYY-MM-DD format."""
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


def validate_recurrence(value: Optional[str]) -> Optional[str]:
    """Validate an optional recurrence cadence."""
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not cleaned:
        return None
    if cleaned not in VALID_RECURRENCES:
        raise ValueError(
            f"Invalid recurrence '{value}'. Choose from: {', '.join(VALID_RECURRENCES)}."
        )
    return cleaned


def normalize_tags(tags: Optional[Sequence[str]]) -> List[str]:
    """Strip, lowercase, and deduplicate a sequence of tags while preserving order."""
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


def validate_non_negative_int(value: int, field_name: str = "value") -> int:
    """Validate that an integer is zero or greater."""
    if value < 0:
        raise ValueError(f"{field_name} cannot be negative.")
    return value


def validate_positive_int(value: int, field_name: str = "value") -> int:
    """Validate that an integer is strictly greater than zero."""
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return value


def normalize_project(value: Optional[str]) -> Optional[str]:
    """Normalize an optional project/category name to lowercase trimmed text."""
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not cleaned:
        return None
    if any(ch.isspace() for ch in cleaned):
        raise ValueError(f"Invalid project name '{value}'. Use hyphens or underscores instead of spaces.")
    return cleaned
