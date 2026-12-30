"""Unit tests for ANSI color helper in src/colors.py."""

import os
import unittest
from unittest.mock import patch

from src.colors import colorize, should_color


class TestColors(unittest.TestCase):
    def test_colorize_enabled_and_disabled(self) -> None:
        self.assertEqual(colorize("high", "red", enabled=False), "high")
        self.assertIn("\033[31mhigh\033[0m", colorize("high", "red", enabled=True))
        self.assertEqual(colorize("text", "unknown", enabled=True), "text")

    def test_should_color_modes_and_no_color(self) -> None:
        self.assertTrue(should_color("always"))
        self.assertFalse(should_color("never"))
        with patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertFalse(should_color("auto"))


if __name__ == "__main__":
    unittest.main()
