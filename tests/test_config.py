"""Unit tests for optional JSON configuration loading."""

import json
import tempfile
import unittest
from pathlib import Path

from src.config import load_config


class TestConfig(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_load_custom_config(self) -> None:
        cfg_path = self.base / "custom.json"
        cfg_path.write_text(
            json.dumps(
                {
                    "store": str(self.base / "my_tasks.json"),
                    "default_priority": "high",
                    "default_sort": "due_date",
                }
            ),
            encoding="utf-8",
        )
        cfg = load_config(cfg_path)
        self.assertEqual(cfg.store, self.base / "my_tasks.json")
        self.assertEqual(cfg.default_priority, "high")
        self.assertEqual(cfg.default_sort, "due_date")

    def test_missing_explicit_config_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            load_config(self.base / "missing.json")

    def test_invalid_config_shape_raises(self) -> None:
        cfg_path = self.base / "bad.json"
        cfg_path.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_config(cfg_path)


if __name__ == "__main__":
    unittest.main()
