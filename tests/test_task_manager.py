"""Unit tests for TaskManager."""

import tempfile
import unittest
from pathlib import Path

from src.task_manager import TaskManager


class TestTaskManager(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = Path(self._tmp.name) / "tasks.json"
        self.manager = TaskManager(self.store)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_add_and_persist_task(self) -> None:
        task = self.manager.add("Write documentation")
        self.assertEqual(task.id, 1)
        self.assertEqual(task.title, "Write documentation")
        self.assertFalse(task.done)

        reloaded = TaskManager(self.store)
        self.assertEqual(len(reloaded.list_tasks()), 1)
        self.assertEqual(reloaded.list_tasks()[0].title, "Write documentation")

    def test_add_empty_title_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.manager.add("   ")

    def test_complete_task(self) -> None:
        task = self.manager.add("Finish tests")
        completed = self.manager.complete(task.id)
        self.assertIsNotNone(completed)
        self.assertTrue(completed.done)
        self.assertEqual(self.manager.list_tasks(show_done=False), [])

    def test_complete_missing_task_returns_none(self) -> None:
        self.assertIsNone(self.manager.complete(999))

    def test_delete_task(self) -> None:
        first = self.manager.add("Task one")
        self.manager.add("Task two")
        self.assertTrue(self.manager.delete(first.id))
        self.assertFalse(self.manager.delete(first.id))
        remaining = self.manager.list_tasks()
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0].title, "Task two")

    def test_priority_validation_and_filtering(self) -> None:
        self.manager.add("Low task", priority="low")
        self.manager.add("High task", priority="high")
        with self.assertRaises(ValueError):
            self.manager.add("Bad task", priority="urgent")
        high_tasks = self.manager.list_tasks(priority="high")
        self.assertEqual([task.title for task in high_tasks], ["High task"])

    def test_edit_task(self) -> None:
        task = self.manager.add("Old title", priority="low")
        updated = self.manager.edit(task.id, title="New title", priority="high")
        self.assertIsNotNone(updated)
        self.assertEqual(updated.title, "New title")
        self.assertEqual(updated.priority, "high")
        self.assertIsNone(self.manager.edit(999, title="Missing"))
        with self.assertRaises(ValueError):
            self.manager.edit(task.id, title="   ")

    def test_search_tasks(self) -> None:
        self.manager.add("Buy groceries")
        self.manager.add("Write project README")
        self.manager.add("Review PR for project")
        matches = self.manager.search("PROJECT")
        self.assertEqual(len(matches), 2)
        self.assertEqual(self.manager.search("   "), [])

    def test_clear_completed_tasks(self) -> None:
        first = self.manager.add("First")
        self.manager.add("Second")
        self.manager.complete(first.id)
        removed = self.manager.clear_completed()
        self.assertEqual(removed, 1)
        self.assertEqual([task.title for task in self.manager.list_tasks()], ["Second"])
        self.assertEqual(self.manager.clear_completed(), 0)

    def test_stats_summary(self) -> None:
        t1 = self.manager.add("Alpha", priority="high")
        self.manager.add("Beta", priority="low")
        self.manager.add("Gamma")
        self.manager.complete(t1.id)
        summary = self.manager.stats()
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["completed"], 1)
        self.assertEqual(summary["pending"], 2)
        self.assertEqual(summary["by_priority"], {"low": 1, "medium": 1, "high": 1})


if __name__ == "__main__":
    unittest.main()
