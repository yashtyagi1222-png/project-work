"""Unit tests for snapshot backup and restore helpers."""

import tempfile
import unittest
from pathlib import Path

from src.backup import create_backup, list_backups, restore_backup
from src.task_manager import TaskManager


class TestBackup(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.store = self.base / "tasks.json"
        self.backup_dir = self.base / "backups"
        self.manager = TaskManager(self.store)
        self.manager.add("Initial task")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_create_list_and_restore_backup(self) -> None:
        snap = create_backup(self.store, backup_dir=self.backup_dir, label="before-edit")
        self.assertTrue(snap.exists())
        self.assertIn("before-edit", snap.name)

        self.manager.add("Second task")
        self.assertEqual(len(TaskManager(self.store).list_tasks()), 2)

        listed = list_backups(self.store, backup_dir=self.backup_dir)
        self.assertEqual(listed, [snap])

        restore_backup(snap, self.store)
        self.assertEqual(len(TaskManager(self.store).list_tasks()), 1)

    def test_missing_store_or_backup_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            create_backup(self.base / "missing.json", backup_dir=self.backup_dir)
        with self.assertRaises(FileNotFoundError):
            restore_backup(self.base / "missing.json", self.store)


if __name__ == "__main__":
    unittest.main()
