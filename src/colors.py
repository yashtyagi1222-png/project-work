"""Minimal ANSI color helper respecting NO_COLOR and TTY detection."""

from __future__ import annotations

import os
import sys
from typing import TextIO

ANSI_CODES = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "cyan": "\033[36m",
}

PRIORITY_COLORS = {
    "high": "red",
    "medium": "yellow",
    "low": "green",
}


def should_color(mode: str = "auto", stream: TextIO = sys.stdout) -> bool:
    """Determine whether ANSI color codes should be emitted."""
    if mode == "always":
        return True
    if mode == "never":
        return False
    if os.environ.get("NO_COLOR"):
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def colorize(text: str, color: str, enabled: bool = True) -> str:
    """Wrap text with ANSI escape sequences when enabled."""
    if not enabled or color not in ANSI_CODES:
        return text
    return f"{ANSI_CODES[color]}{text}{ANSI_CODES['reset']}"
