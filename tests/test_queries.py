"""Unit tests for reusable query filtering, sorting, and search helpers."""

import unittest

from src.queries import filter_tasks, search_tasks, sort_tasks
from src.task_manager import Task


class TestQueries(unittest.TestCase):
    def setUp(self) -> None:
        self.t1 = Task(id=1, title="Build API", priority="high", project="backend", tags=["api"], due_date="2026-12-10")
        self.t2 = Task(id=2, title="Write docs", priority="low", project="docs", tags=["writing"], notes="Include API examples")
        self.t3 = Task(id=3, title="Fix bug #42", priority="medium", project="backend", tags=["bug"], archived=True)
        self.tasks = [self.t1, self.t2, self.t3]

    def test_filter_and_sort_tasks(self) -> None:
        active = filter_tasks(self.tasks, sort_by="priority")
        self.assertEqual([t.id for t in active], [1, 2])
        with_archived = filter_tasks(self.tasks, include_archived=True, project="backend")
        self.assertEqual([t.id for t in with_archived], [1, 3])
        by_due = sort_tasks([self.t2, self.t1], sort_by="due_date")
        self.assertEqual([t.id for t in by_due], [1, 2])

    def test_search_substring_and_regex(self) -> None:
        self.assertEqual([t.id for t in search_tasks(self.tasks, "api")], [1, 2])
        self.assertEqual([t.id for t in search_tasks(self.tasks, "api", tag="writing")], [2])
        self.assertEqual(
            [t.id for t in search_tasks(self.tasks, r"bug\s+#\d+", use_regex=True)],
            [3],
        )
        with self.assertRaises(ValueError):
            search_tasks(self.tasks, "[invalid", use_regex=True)


if __name__ == "__main__":
    unittest.main()
