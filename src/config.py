"""Optional JSON configuration loader for default CLI settings."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.task_manager import DEFAULT_STORE
from src.validation import validate_priority, validate_sort_key

DEFAULT_CONFIG_PATH = Path("taskrc.json")


@dataclass
class AppConfig:
    """Default settings loaded from a JSON config file."""

    store: Path = DEFAULT_STORE
    default_priority: str = "medium"
    default_sort: str = "id"

    def __post_init__(self) -> None:
        self.store = Path(self.store)
        validate_priority(self.default_priority)
        validate_sort_key(self.default_sort)


def load_config(config_path: Optional[Path | str] = None) -> AppConfig:
    """Load configuration from JSON if present, otherwise return defaults."""
    path = Path(config_path) if config_path is not None else DEFAULT_CONFIG_PATH
    if not path.exists():
        if config_path is not None:
            raise FileNotFoundError(f"Config file not found: {path}")
        return AppConfig()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Config file must contain a JSON object.")
    return AppConfig(
        store=data.get("store", DEFAULT_STORE),
        default_priority=data.get("default_priority", "medium"),
        default_sort=data.get("default_sort", "id"),
    )
