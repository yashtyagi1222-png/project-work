"""Unit tests for reusable task templates."""

import tempfile
import unittest
from pathlib import Path

from src.task_manager import TaskManager
from src.templates import apply_template, delete_template, load_templates, save_template


class TestTemplates(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.tpl_file = self.base / "templates.json"
        self.manager = TaskManager(self.base / "tasks.json")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_save_list_apply_and_delete_template(self) -> None:
        src = self.manager.add(
            "Sprint release",
            priority="high",
            tags=["release"],
            notes="Follow checklist",
            project="backend",
            estimate_minutes=45,
        )
        self.manager.add_subtask(src.id, "Run tests")
        save_template("Release", src, path=self.tpl_file)

        loaded = load_templates(self.tpl_file)
        self.assertIn("release", loaded)

        created = apply_template(
            self.manager,
            "RELEASE",
            title="v0.7.0 Release",
            due_date="2026-12-31",
            path=self.tpl_file,
        )
        self.assertEqual(created.title, "v0.7.0 Release")
        self.assertEqual(created.due_date, "2026-12-31")
        self.assertEqual(created.project, "backend")
        self.assertEqual(created.estimate_minutes, 45)
        self.assertEqual(len(created.subtasks), 1)
        self.assertFalse(created.subtasks[0].done)

        self.assertTrue(delete_template("release", path=self.tpl_file))
        self.assertFalse(delete_template("release", path=self.tpl_file))
        with self.assertRaises(ValueError):
            apply_template(self.manager, "missing", path=self.tpl_file)


if __name__ == "__main__":
    unittest.main()
