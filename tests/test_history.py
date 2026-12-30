"""Unit tests for append-only JSONL history logging."""

import tempfile
import unittest
from pathlib import Path

from src.history import read_history, record_event


class TestHistory(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.log = Path(self._tmp.name) / "history.jsonl"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_record_and_read_newest_first(self) -> None:
        self.assertEqual(read_history(self.log), [])
        record_event(self.log, "added", task_id=1, detail="First")
        record_event(self.log, "completed", task_id=1, detail="First")
        entries = read_history(self.log)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["event"], "completed")
        self.assertEqual(len(read_history(self.log, limit=1)), 1)


if __name__ == "__main__":
    unittest.main()
