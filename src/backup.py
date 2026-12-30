"""Snapshot backup and restore helpers for task JSON stores."""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional


def default_backup_dir(store_path: Path | str) -> Path:
    """Return the default backup directory next to the task store."""
    store = Path(store_path)
    return store.parent / ".task_backups"


def create_backup(
    store_path: Path | str,
    backup_dir: Optional[Path | str] = None,
    label: Optional[str] = None,
) -> Path:
    """Copy the current task store into a timestamped backup file."""
    source = Path(store_path)
    if not source.exists():
        raise FileNotFoundError(f"Task store not found: {source}")
    target_dir = Path(backup_dir) if backup_dir is not None else default_backup_dir(source)
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    suffix = f"-{label.strip().lower()}" if label and label.strip() else ""
    dest = target_dir / f"{source.stem}-{stamp}{suffix}.json"
    shutil.copy2(source, dest)
    return dest


def list_backups(
    store_path: Path | str,
    backup_dir: Optional[Path | str] = None,
) -> List[Path]:
    """List available backup files newest-first."""
    source = Path(store_path)
    target_dir = Path(backup_dir) if backup_dir is not None else default_backup_dir(source)
    if not target_dir.exists():
        return []
    return sorted(target_dir.glob(f"{source.stem}-*.json"), reverse=True)


def restore_backup(backup_path: Path | str, store_path: Path | str) -> Path:
    """Restore a backup JSON snapshot over the given task store."""
    source = Path(backup_path)
    if not source.exists():
        raise FileNotFoundError(f"Backup file not found: {source}")
    destination = Path(store_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return destination
