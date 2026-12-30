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


if __name__ == "__main__":
    unittest.main()
