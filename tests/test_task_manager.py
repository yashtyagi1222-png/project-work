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

    def test_due_date_and_tags_validation(self) -> None:
        task = self.manager.add(
            "Submit report",
            due_date="2026-12-31",
            tags=["Work", "work", "  Urgent  "],
        )
        self.assertEqual(task.due_date, "2026-12-31")
        self.assertEqual(task.tags, ["work", "urgent"])
        with self.assertRaises(ValueError):
            self.manager.add("Invalid date", due_date="31-12-2026")

    def test_edit_due_date_and_tags(self) -> None:
        task = self.manager.add("Draft outline", due_date="2026-11-01", tags=["draft"])
        updated = self.manager.edit(task.id, due_date="", tags=["Final", "final"])
        self.assertIsNotNone(updated)
        self.assertIsNone(updated.due_date)
        self.assertEqual(updated.tags, ["final"])

    def test_reopen_task(self) -> None:
        task = self.manager.add("Review notes")
        self.manager.complete(task.id)
        reopened = self.manager.reopen(task.id)
        self.assertIsNotNone(reopened)
        self.assertFalse(reopened.done)
        self.assertIsNone(self.manager.reopen(999))

    def test_tag_filter_and_sorting(self) -> None:
        self.manager.add("No date low", priority="low", tags=["ops"])
        self.manager.add("Later high", priority="high", due_date="2026-12-20", tags=["ops"])
        self.manager.add("Sooner med", priority="medium", due_date="2026-12-05", tags=["dev"])
        self.assertEqual(len(self.manager.list_tasks(tag="OPS")), 2)
        by_priority = [t.title for t in self.manager.list_tasks(sort_by="priority")]
        self.assertEqual(by_priority, ["Later high", "Sooner med", "No date low"])
        by_due = [t.title for t in self.manager.list_tasks(sort_by="due_date")]
        self.assertEqual(by_due, ["Sooner med", "Later high", "No date low"])

    def test_overdue_tasks(self) -> None:
        past = self.manager.add("Past due", due_date="2026-01-10")
        done_past = self.manager.add("Already done", due_date="2026-01-05")
        self.manager.complete(done_past.id)
        self.manager.add("Future", due_date="2026-12-31")
        overdue = self.manager.overdue(as_of="2026-06-01")
        self.assertEqual([t.id for t in overdue], [past.id])

    def test_atomic_save_leaves_no_temp_files(self) -> None:
        self.manager.add("Safe write")
        leftovers = list(Path(self._tmp.name).glob("*.tmp"))
        self.assertEqual(leftovers, [])
        self.assertTrue(self.store.exists())

    def test_notes_add_edit_and_search(self) -> None:
        task = self.manager.add("Prepare demo", notes="  Include live metrics  ")
        self.assertEqual(task.notes, "Include live metrics")
        self.assertEqual([t.id for t in self.manager.search("metrics")], [task.id])
        self.manager.edit(task.id, notes="Updated agenda")
        self.assertEqual(self.manager.get(task.id).notes, "Updated agenda")
        self.assertEqual([t.id for t in self.manager.search("agenda")], [task.id])

    def test_archive_workflow_and_stats(self) -> None:
        t1 = self.manager.add("Old task", due_date="2026-01-01")
        t2 = self.manager.add("Active task")
        self.manager.complete(t1.id)
        self.assertEqual(self.manager.archive_completed(), 1)
        self.assertEqual([t.id for t in self.manager.list_tasks()], [t2.id])
        self.assertEqual(len(self.manager.list_tasks(include_archived=True)), 2)
        self.assertEqual(self.manager.stats()["archived"], 1)
        self.assertEqual(self.manager.overdue(as_of="2026-06-01"), [])
        self.assertIsNotNone(self.manager.unarchive(t1.id))
        self.assertEqual(len(self.manager.list_tasks()), 2)

    def test_due_before_and_tag_counts(self) -> None:
        self.manager.add("Early", due_date="2026-03-01", tags=["work", "urgent"])
        self.manager.add("Late", due_date="2026-09-01", tags=["work"])
        archived = self.manager.add("Hidden", due_date="2026-02-01", tags=["old"])
        self.manager.archive(archived.id)
        due_soon = self.manager.list_tasks(due_before="2026-04-01")
        self.assertEqual([t.title for t in due_soon], ["Early"])
        self.assertEqual(self.manager.tag_counts(), {"urgent": 1, "work": 2})
        self.assertEqual(
            self.manager.tag_counts(include_archived=True),
            {"old": 1, "urgent": 1, "work": 2},
        )

    def test_subtask_lifecycle(self) -> None:
        task = self.manager.add("Release checklist")
        self.assertIsNotNone(self.manager.add_subtask(task.id, "Tag commit"))
        self.assertIsNotNone(self.manager.add_subtask(task.id, "Publish notes"))
        self.assertIsNotNone(self.manager.set_subtask_done(task.id, 1, done=True))
        self.assertIsNone(self.manager.set_subtask_done(task.id, 5, done=True))
        self.assertTrue(self.manager.remove_subtask(task.id, 2))
        self.assertFalse(self.manager.remove_subtask(task.id, 2))
        reloaded = TaskManager(self.store).get(task.id)
        self.assertEqual(len(reloaded.subtasks), 1)
        self.assertTrue(reloaded.subtasks[0].done)

    def test_recurring_task_and_next_due_date(self) -> None:
        from src.task_manager import next_due_date

        self.assertEqual(next_due_date("2026-01-31", "monthly"), "2026-02-28")
        self.assertEqual(next_due_date("2026-12-31", "daily"), "2027-01-01")
        self.assertEqual(next_due_date("2026-12-01", "weekly"), "2026-12-08")

        task = self.manager.add(
            "Standup",
            due_date="2026-12-01",
            recurrence="weekly",
            tags=["team"],
        )
        self.manager.add_subtask(task.id, "Share blockers")
        self.manager.set_subtask_done(task.id, 1, done=True)
        self.manager.complete(task.id)

        all_tasks = self.manager.list_tasks()
        self.assertEqual(len(all_tasks), 2)
        follow_up = all_tasks[1]
        self.assertFalse(follow_up.done)
        self.assertEqual(follow_up.due_date, "2026-12-08")
        self.assertFalse(follow_up.subtasks[0].done)

    def test_duplicate_and_tag_helpers(self) -> None:
        task = self.manager.add("Template", priority="high", tags=["core"])
        self.manager.add_subtask(task.id, "Step one")
        clone = self.manager.duplicate(task.id)
        self.assertIsNotNone(clone)
        self.assertNotEqual(clone.id, task.id)
        self.assertEqual(clone.tags, ["core"])
        self.assertEqual(len(clone.subtasks), 1)
        self.assertIsNone(self.manager.duplicate(999))

        self.manager.add_tag(clone.id, "Copy")
        self.manager.remove_tag(clone.id, "CORE")
        self.assertEqual(self.manager.get(clone.id).tags, ["copy"])
        with self.assertRaises(ValueError):
            self.manager.add_tag(clone.id, "   ")

    def test_time_tracking_blockers_and_due_soon(self) -> None:
        first = self.manager.add("API schema", due_date="2026-12-02", estimate_minutes=60)
        second = self.manager.add("UI integration", due_date="2026-12-05", estimate_minutes=90)
        self.manager.add("Far future", due_date="2026-12-30")

        self.manager.log_time(first.id, 45)
        self.manager.log_time(first.id, 15)
        with self.assertRaises(ValueError):
            self.manager.log_time(first.id, 0)

        summary = self.manager.stats()
        self.assertEqual(summary["total_estimate_minutes"], 150)
        self.assertEqual(summary["total_logged_minutes"], 60)

        self.manager.add_blocker(second.id, first.id)
        with self.assertRaises(ValueError):
            self.manager.add_blocker(first.id, first.id)
        with self.assertRaises(ValueError):
            self.manager.add_blocker(first.id, 999)

        self.assertTrue(self.manager.is_blocked(self.manager.get(second.id)))
        ready = [t.id for t in self.manager.list_tasks(ready_only=True)]
        self.assertNotIn(second.id, ready)
        self.assertIn(first.id, ready)

        self.manager.complete(first.id)
        self.assertFalse(self.manager.is_blocked(self.manager.get(second.id)))
        self.manager.remove_blocker(second.id, first.id)
        self.assertEqual(self.manager.get(second.id).blocked_by, [])

        upcoming = [t.id for t in self.manager.due_soon(days=7, as_of="2026-12-01")]
        self.assertEqual(upcoming, [second.id])

    def test_dependency_cycle_detection(self) -> None:
        a = self.manager.add("Task A")
        b = self.manager.add("Task B")
        c = self.manager.add("Task C")
        self.manager.add_blocker(b.id, a.id)
        self.manager.add_blocker(c.id, b.id)
        with self.assertRaises(ValueError):
            self.manager.add_blocker(a.id, c.id)
        with self.assertRaises(ValueError):
            self.manager.add_blocker(a.id, b.id)

    def test_project_filtering_and_bulk_ops(self) -> None:
        t1 = self.manager.add("API", project="Backend")
        t2 = self.manager.add("Docs", project="docs")
        t3 = self.manager.add("DB", project="backend")
        self.assertEqual([t.id for t in self.manager.list_tasks(project="BACKEND")], [t1.id, t3.id])
        self.assertEqual(self.manager.project_counts(), {"backend": 2, "docs": 1})

        self.assertEqual(self.manager.bulk_add_tag([t1.id, t3.id, 999], "q1"), [t1.id, t3.id])
        self.assertIn("q1", self.manager.get(t1.id).tags)
        self.assertEqual(self.manager.bulk_complete([t1.id, t2.id]), [t1.id, t2.id])
        self.assertTrue(self.manager.get(t1.id).done)
        self.assertEqual(self.manager.bulk_archive([t1.id, t2.id]), [t1.id, t2.id])
        self.assertEqual(self.manager.project_counts(), {"backend": 1})

    def test_find_completed_at_bulk_untag_delete_and_history(self) -> None:
        from src.history import read_history

        hist_path = Path(self._tmp.name) / "audit.jsonl"
        mgr = TaskManager(Path(self._tmp.name) / "hist_tasks.json", history_path=hist_path)
        t1 = mgr.add("Release v1.0", tags=["rel"], project="core")
        t2 = mgr.add("Fix typo #7", tags=["rel"], project="docs")

        self.assertEqual([t.id for t in mgr.find(r"typo\s+#\d+", use_regex=True)], [t2.id])
        self.assertEqual([t.id for t in mgr.find("release", project="core")], [t1.id])

        mgr.complete(t1.id)
        self.assertIsNotNone(mgr.get(t1.id).completed_at)
        mgr.reopen(t1.id)
        self.assertIsNone(mgr.get(t1.id).completed_at)

        self.assertEqual(mgr.bulk_remove_tag([t1.id, t2.id], "rel"), [t1.id, t2.id])
        self.assertEqual(mgr.get(t1.id).tags, [])
        self.assertEqual(mgr.bulk_delete([t2.id, 999]), [t2.id])
        self.assertEqual(len(mgr.list_tasks()), 1)

        events = [e["event"] for e in read_history(hist_path)]
        self.assertIn("added", events)
        self.assertIn("completed", events)
        self.assertIn("reopened", events)
        self.assertIn("deleted", events)


if __name__ == "__main__":
    unittest.main()
