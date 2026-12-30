"""Unit tests for task export and import helpers."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from src.io_utils import export_csv, export_json, import_json
from src.task_manager import TaskManager


class TestIOUtils(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.manager = TaskManager(self.base / "tasks.json")
        t1 = self.manager.add(
            "Ship v0.3.0",
            priority="high",
            due_date="2026-12-31",
            tags=["release", "cli"],
        )
        self.manager.complete(t1.id)
        self.manager.add("Write docs", priority="low", tags=["docs"])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_export_and_import_json(self) -> None:
        out = self.base / "backup.json"
        exported = export_json(self.manager.list_tasks(), out)
        self.assertEqual(exported, 2)

        target = TaskManager(self.base / "restored.json")
        imported = import_json(target, out)
        self.assertEqual(imported, 2)
        restored = target.list_tasks()
        self.assertEqual(restored[0].title, "Ship v0.3.0")
        self.assertTrue(restored[0].done)
        self.assertEqual(restored[0].tags, ["release", "cli"])
        self.assertEqual(restored[1].due_date, None)

    def test_export_csv(self) -> None:
        out = self.base / "tasks.csv"
        exported = export_csv(self.manager.list_tasks(), out)
        self.assertEqual(exported, 2)
        with out.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["tags"], "release,cli")
        self.assertEqual(rows[0]["due_date"], "2026-12-31")

    def test_import_rejects_invalid_shape(self) -> None:
        bad = self.base / "bad.json"
        bad.write_text(json.dumps({"not": "a list"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            import_json(self.manager, bad)


if __name__ == "__main__":
    unittest.main()
